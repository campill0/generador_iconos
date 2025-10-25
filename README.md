# Generador de Iconos para Mapas Mentales

Aplicacion FastAPI mas HTML/JavaScript que analiza un texto largo (mapa mental), sugiere conceptos clave y permite generar iconos minimalistas mediante la API de OpenAI.

## Requisitos previos

- Python 3.10 o superior
- Una clave valida de OpenAI en la variable de entorno `OPENAI_API_KEY`

Configura la variable en Windows (PowerShell):

```powershell
setx OPENAI_API_KEY "tu_clave_aqui"
```

Vuelve a abrir la terminal para que el cambio surta efecto.

## Instalacion

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecucion

```powershell
uvicorn main:app --reload --app-dir . --reload-dir .
```

Abre `index.html` en tu navegador y realiza las operaciones desde la interfaz.

## Scripts incluidos

- `start_app.bat`: Inicia el servidor en `http://localhost:8000` y abre la interfaz en el navegador predeterminado.
- `stop_app.bat`: Cierra los procesos de `uvicorn` que esten ejecutandose.

## Funcionamiento

1. Pega tu texto o mapa mental en la interfaz.
2. Opcional: indica una cantidad de conceptos sugeridos.
3. Pulsa **Detectar iconos** para obtener la lista de conceptos.
4. Selecciona conceptos individuales o multiples y pulsa **Generar iconos**.
5. Las imagenes se guardan automaticamente en la carpeta `descargas/` con nombres unicos (`icono_<concepto>_<timestamp>.png`).

## Estructura del proyecto

- `main.py`: Backend FastAPI con endpoints para deteccion de conceptos y generacion de iconos.
- `index.html`: Interfaz principal.
- `script.js`: Logica de la interfaz (fetch, render de conceptos, peticion de imagenes).
- `requirements.txt`: Dependencias necesarias.
- `descargas/`: Carpeta donde se almacenan las imagenes generadas.
- `start_app.bat` / `stop_app.bat`: Scripts auxiliares para Windows.

## Notas adicionales

- Los iconos se generan con `gpt-image-1-mini` siguiendo la plantilla de prompt especificada.
- El backend expone los archivos de `descargas/` como estaticos en `http://localhost:8000/descargas/<archivo>.png`.
- La interfaz usa peticiones `fetch` directas a `http://localhost:8000`; asegurate de que el servidor este activo antes de operar.
