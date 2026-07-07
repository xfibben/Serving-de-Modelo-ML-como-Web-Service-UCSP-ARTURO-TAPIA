# Segunda tarea - API de transcripcion de audio con FastAPI

## Enlaces importantes

Una vez iniciado el proyecto, abrir:

- Frontend opcional de uso: http://localhost:8000/
- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/health

Iniciar el proyecto con docker:

```bash
git clone https://github.com/xfibben/Serving-de-Modelo-ML-como-Web-Service-UCSP-ARTURO-TAPIA.git
cd Serving-de-Modelo-ML-como-Web-Service-UCSP-ARTURO-TAPIA
docker compose up --build
```

El primer build puede tardar porque Docker instala dependencias, instala `ffmpeg` y descarga el modelo `small`.


El proyecto usa `openai/whisper-small` mediante la libreria `openai-whisper` para transcribir audio a texto. se envia un archivo de audio y la API devuelve la transcripcion, el idioma detectado, el tiempo de inferencia y metadatos del archivo.

## Modelo

- Modelo: `openai/whisper-small`
- Tarea: transcripcion de audio a texto
- Libreria: `openai-whisper`
- Tipo: modelo pre-entrenado

El modelo se carga una sola vez al iniciar el servidor y queda disponible en memoria para las siguientes peticiones.

## Estructura

```text
segunda tarea/
├── main.py
├── model.py
├── schemas.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── sample_audio/
│   └── miguel_grau_prueba.mp3
└── README.md
```

## Requisitos cubiertos

- `GET /health`: confirma que la API esta activa y que el modelo fue cargado.
- `POST /predict`: recibe un archivo de audio y retorna la transcripcion.
- Validacion de inputs: tipo de archivo, extension, tamano maximo y campo opcional de idioma.
- Modelo en memoria: Whisper se carga al iniciar el servidor, no en cada request.
- Respuesta estructurada: incluye transcripcion, idioma detectado, tiempo de inferencia y metadatos.


## Instalacion local en caso no se use dockeer

Crear y activar un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Ejecutar la API:

```bash
uvicorn main:app --reload
```

La primera ejecucion puede tardar porque Whisper descarga el modelo `small`.

La API quedara disponible en:

- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Ejemplo de health check

```bash
curl http://127.0.0.1:8000/health
```

Respuesta esperada:

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_name": "openai/whisper-small",
  "model_version": "1.0.0",
  "task": "audio-transcription"
}
```

## Ejemplo de prediccion

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -F "audio_file=@sample_audio/miguel_grau_prueba.wav" \
  -F "language=es"
```

Respuesta esperada:

```json
{
  "transcription": "este es un ejemplo de audio transcrito.",
  "detected_language": "es",
  "inference_time_ms": 1534.22,
  "duration_seconds": 4.8,
  "model_name": "openai/whisper-small",
  "model_version": "1.0.0",
  "metadata": {
    "filename": "audio_ejemplo.mp3",
    "content_type": "audio/mpeg",
    "file_size_mb": 0.412,
    "language_hint": "es"
  }
}
```

Tambien se puede probar desde Swagger en:

```text
http://127.0.0.1:8000/docs
```

## Audio de prueba incluido

Si no se desea usar el frontend ni grabar desde el microfono, se incluye un audio corto de prueba en:

```text
sample_audio/miguel_grau_prueba.mp3
```
es un audio descargado de YouTube.

## Ejecutar con Docker

Opcion recomendada:

```bash
docker compose up --build
```

Luego abrir:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/docs
