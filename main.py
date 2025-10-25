import base64
import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, List, Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel, Field, validator


logger = logging.getLogger("icon-generator")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "descargas"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

PROMPT_TEMPLATE = (
    "Pictograma minimalista, icono plano, fondo transparente, colores solidos, "
    "lineas limpias, estilo universal para mapas mentales, sin texto en la imagen, "
    "representacion visual clara del concepto {concepto}, 256x256"
)

client = OpenAI()

app = FastAPI(title="Generador de Iconos")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/descargas", StaticFiles(directory=DOWNLOAD_DIR), name="descargas")


class DetectIconsRequest(BaseModel):
    text: str = Field(..., min_length=1)
    icon_count: Optional[int] = Field(None, ge=1, le=30)
    verbosity: Optional[Literal["low", "medium", "high"]] = Field(
        None, description="Controla la verbosidad del texto devuelto."
    )
    reasoning_effort: Optional[
        Literal["minimal", "low", "medium", "high"]
    ] = Field(None, description="Establece el esfuerzo de razonamiento del modelo.")

    @validator("text")
    def validate_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El texto no puede estar vacio.")
        return cleaned

    @validator("verbosity", "reasoning_effort", pre=True)
    def normalize_choice(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        return str(value).strip().lower() or None


class DetectIconsResponse(BaseModel):
    concepts: List[str]


class GenerateIconsRequest(BaseModel):
    concepts: List[str] = Field(..., min_items=1)

    @validator("concepts")
    def validate_concepts(cls, value: List[str]) -> List[str]:
        cleaned = [concept.strip() for concept in value if concept.strip()]
        if not cleaned:
            raise ValueError("Se requiere al menos un concepto valido.")
        return cleaned


class GenerateIconResult(BaseModel):
    concept: str
    file_name: str
    url: str


class GenerateIconsResponse(BaseModel):
    icons: List[GenerateIconResult]


def count_words(text: str) -> int:
    return len(re.findall(r"\w+", text))


def determine_icon_range(text: str, icon_count: Optional[int]) -> tuple[int, int]:
    if icon_count:
        return icon_count, icon_count

    total_words = count_words(text)
    if total_words < 200:
        return 5, 10
    if total_words <= 600:
        return 10, 20
    return 20, 30


def build_detection_prompt(
    text: str, min_icons: int, max_icons: int
) -> tuple[str, str]:
    instructions = (
        "Analiza el mapa mental proporcionado y devuelve unicamente una lista JSON "
        "con nombres de conceptos representables como iconos. "
        f"Proporciona entre {min_icons} y {max_icons} conceptos diferentes y utiles. "
        "No expliques nada mas, no incluyas texto adicional ni comentarios."
    )
    developer_text = (
        f"{instructions}\n\n"
        "Formato de salida obligatorio: lista JSON simple de strings.\n"
        'Ejemplo: ["Inicio", "Registro"]'
    )
    user_text = f"Texto a analizar:\n{text.strip()}"
    return developer_text, user_text


def parse_concepts(raw_response: str) -> List[str]:
    raw_response = raw_response.strip()
    try:
        parsed = json.loads(raw_response)
        if not isinstance(parsed, list):
            raise ValueError("La respuesta no es una lista JSON.")
        concepts = [str(item).strip() for item in parsed if str(item).strip()]
        return list(dict.fromkeys(concepts))
    except (json.JSONDecodeError, ValueError) as err:
        start = raw_response.find("[")
        end = raw_response.rfind("]")
        if start != -1 and end != -1:
            try:
                parsed = json.loads(raw_response[start : end + 1])
                if not isinstance(parsed, list):
                    raise ValueError from err
                concepts = [str(item).strip() for item in parsed if str(item).strip()]
                return list(dict.fromkeys(concepts))
            except Exception as inner_err:
                raise HTTPException(
                    status_code=502,
                    detail="No se pudo interpretar la respuesta del modelo.",
                ) from inner_err
        raise HTTPException(
            status_code=502,
            detail="No se pudo interpretar la respuesta del modelo.",
        ) from err


def extract_response_text(response: Any) -> str:
    """
    Extrae contenido textual de respuestas del endpoint Responses manejando
    diferentes estructuras serializadas por el SDK de OpenAI.
    """
    text = getattr(response, "output_text", None)
    if text:
        return str(text).strip()

    output = getattr(response, "output", None)
    if not output:
        return ""

    fragments: List[str] = []

    for item in output:
        if isinstance(item, dict):
            content_items = item.get("content") or []
        else:
            content_items = getattr(item, "content", None) or []

        if not content_items:
            fragments.append(str(item))
            continue

        for content in content_items:
            # Manejar objetos Pydantic
            text_attr = getattr(content, "text", None)
            if hasattr(text_attr, "value"):
                fragments.append(str(text_attr.value))
                continue
            if isinstance(text_attr, str):
                fragments.append(text_attr)
                continue
            if text_attr:
                fragments.append(str(text_attr))
                continue

            # Manejar dicts en caso de que content sea un dict sin atributos
            if isinstance(content, dict):
                text_value = content.get("text")
                if isinstance(text_value, dict):
                    value = text_value.get("value")
                    if value:
                        fragments.append(str(value))
                        continue
                elif text_value:
                    fragments.append(str(text_value))
                    continue
                value = content.get("value")
                if value:
                    fragments.append(str(value))
                continue

            value_attr = getattr(content, "value", None)
            if value_attr:
                fragments.append(str(value_attr))

    return "\n".join(fragments).strip()


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_") or "icono"


def build_filename(concept: str) -> str:
    slug = slugify(concept)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    return f"icono_{slug}_{timestamp}.png"


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.post("/detect-icons", response_model=DetectIconsResponse)
def detect_icons(payload: DetectIconsRequest) -> DetectIconsResponse:
    min_icons, max_icons = determine_icon_range(payload.text, payload.icon_count)
    developer_prompt, user_prompt = build_detection_prompt(
        payload.text, min_icons, max_icons
    )
    input_messages = [
        {
            "role": "developer",
            "content": [{"type": "input_text", "text": developer_prompt}],
        },
        {
            "role": "user",
            "content": [{"type": "input_text", "text": user_prompt}],
        },
    ]

    verbosity = payload.verbosity or "medium"
    reasoning_effort = payload.reasoning_effort or "low"

    logger.info(
        "Detect icons: longitud texto=%d, icon_count=%s, rango=%s-%s",
        len(payload.text),
        payload.icon_count,
        min_icons,
        max_icons,
    )
    logger.info("Prompt developer enviado a gpt-5-nano:\n%s", developer_prompt)
    logger.info("Prompt user enviado a gpt-5-nano:\n%s", user_prompt)

    text_options: dict[str, Any] = {"format": {"type": "text"}}
    if verbosity:
        text_options["verbosity"] = verbosity

    reasoning_options: dict[str, Any] = {
        "effort": reasoning_effort,
        "summary": "auto",
    }

    request_params = {
        "model": "gpt-5-nano",
        "input": input_messages,
        "text": text_options,
        "reasoning": reasoning_options,
        "max_output_tokens": 8000,
    }
    logger.info(
        "Parametros de la peticion (sin input): %s",
        {k: v for k, v in request_params.items() if k != "input"},
    )
    logger.info(
        "Mensajes enviados: %s",
        json.dumps(input_messages, ensure_ascii=False),
    )

    try:
        completion = client.responses.create(**request_params)
    except Exception as exc:
        logger.exception("Error llamando a gpt-5-nano: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="No se pudo procesar la solicitud con el modelo de lenguaje.",
        ) from exc

    try:
        logger.info(
            "Respuesta gpt-5-nano: %s",
            json.dumps(completion.model_dump(), ensure_ascii=False, default=str),
        )
    except Exception:
        logger.info("Respuesta gpt-5-nano (repr): %r", completion)

    raw = extract_response_text(completion)
    logger.info("Texto crudo extraido: %r", raw)
    if not raw:
        raise HTTPException(
            status_code=502,
            detail="El modelo no devolvio resultados.",
        )

    concepts = parse_concepts(raw)
    if len(concepts) < min_icons:
        concepts = concepts[:max_icons]

    return DetectIconsResponse(concepts=concepts[: max_icons])


@app.post("/generate-icons", response_model=GenerateIconsResponse)
def generate_icons(payload: GenerateIconsRequest) -> GenerateIconsResponse:
    saved_icons: List[GenerateIconResult] = []

    for concept in payload.concepts:
        prompt = PROMPT_TEMPLATE.format(concepto=concept)
        try:
            image = client.images.generate(
                model="gpt-image-1-mini",
                prompt=prompt,
                size="256x256",
                quality="low",
                transparent=True,
            )
        except Exception as exc:
            logger.exception("Error generando imagen para '%s': %s", concept, exc)
            raise HTTPException(
                status_code=502,
                detail=f"No se pudo generar el icono para '{concept}'.",
            ) from exc

        if not image.data:
            raise HTTPException(
                status_code=502,
                detail=f"El modelo no devolvio datos para '{concept}'.",
            )

        image_base64 = image.data[0].b64_json
        if not image_base64:
            raise HTTPException(
                status_code=502,
                detail=f"No se pudo obtener la imagen para '{concept}'.",
            )

        file_name = build_filename(concept)
        file_path = DOWNLOAD_DIR / file_name
        try:
            with open(file_path, "wb") as file:
                file.write(base64.b64decode(image_base64))
        except OSError as exc:
            logger.exception("Error guardando la imagen '%s': %s", file_path, exc)
            raise HTTPException(
                status_code=500,
                detail=f"No se pudo guardar la imagen para '{concept}'.",
            ) from exc

        saved_icons.append(
            GenerateIconResult(
                concept=concept,
                file_name=file_name,
                url=f"/descargas/{file_name}",
            )
        )

    return GenerateIconsResponse(icons=saved_icons)


if not os.getenv("OPENAI_API_KEY"):
    logger.warning(
        "La variable de entorno OPENAI_API_KEY no esta definida. "
        "Las llamadas a la API fallaran hasta que se configure."
    )
