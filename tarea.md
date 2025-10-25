Quiero que programes una aplicación sencilla que cumpla exactamente estos requisitos:

OBJETO:
Aplicación que recibe un texto largo como input y sugiere posibles iconos asociados a conceptos clave. El usuario podrá decidir individualmente qué iconos generar y cuándo.

FLUJO FUNCIONAL:
1. El usuario pega un texto (será un mapa mental).
2. Hay un campo opcional llamado “Cantidad de iconos sugeridos”.
3. Botón “Detectar iconos”.
4. Se llama a gpt-5-nano para:
   - Detectar conceptos representables como iconos.
   - El número de conceptos sugeridos será:
        a) Si el usuario especifica una cantidad → usar ese número
        b) Si el usuario no especifica nada → aplicar estos criterios automáticos:
              - Si el texto tiene menos de 200 palabras → 5 a 10 conceptos
              - Si el texto tiene entre 200 y 600 palabras → 10 a 20 conceptos
              - Si el texto tiene más de 600 palabras → máximo 30 conceptos
   - Devolver únicamente una lista con los nombres de los conceptos en JSON:
        ["Inicio", "Registro", "Ciudadano", "Firma", "Sello"]
5. La interfaz muestra la lista con:
   - Checkbox para selección múltiple
   - Botón “Generar icono” en cada elemento
6. Al solicitar generar iconos (uno o varios):
   - Para cada concepto seleccionado
   - Se genera un prompt con gpt-5-nano con este formato exacto:
        "Pictograma minimalista, icono plano, fondo transparente, colores sólidos, líneas limpias, estilo universal para mapas mentales, sin texto en la imagen, representación visual clara del concepto <CONCEPTO>, 256x256"
   - Se llama a la API de imágenes con:
        client.images.generate(
            model="gpt-image-1-mini",
            prompt=prompt_icono,
            size="256x256",
            quality="low",
            transparent=True
        )
7. Mostrar las imágenes generadas en pantalla inmediatamente.

REQUISITOS DE ARCHIVO:
- Descargar automáticamente cada imagen en una carpeta “descargas” dentro del proyecto.
- Nombre único legible para cada imagen evitando colisiones:
     icono_<NombreConcepto>_<timestamp o UUID>.png

MODELOS A UTILIZAR:
- gpt-5-nano para análisis de texto y generación de prompts
- gpt-image-1-mini para iconos

ESTILO VISUAL DE LOS ICONOS:
- Pictograma vectorial
- Fondo transparente (obligatorio)
- Sin texto en la imagen
- Líneas limpias y colores sólidos
- Perspectiva frontal o perfil clara
- Deben ser funcionales y reconocibles en mapas mentales

TECNOLOGÍAS:
- Python 3.x
- FastAPI en el backend
- HTML + JavaScript sin frameworks pesados en el frontend
- API de OpenAI accediendo desde la variable de entorno OPENAI_API_KEY

ENTREGABLES DEL PROYECTO:
- main.py (FastAPI)
- index.html
- script.js con fetch/AJAX
- requirements.txt
- README.md con instrucciones:
      uvicorn main:app --reload
- Carpeta “descargas”
- Script start_app.bat que:
   a) arranque FastAPI en localhost:8000
   b) abra index.html en el navegador predeterminado
- Script stop_app.bat que cierre procesos uvicorn activos

ACLARACIONES:
- No pedir la API Key al usuario en la UI
- Manejo básico de errores
- Código limpio, modular y comentado
- No usar frameworks frontend pesados
- Priorizar simplicidad y funcionalidad mínima viable

Genera el proyecto completo y listo para ejecutar en Windows.
