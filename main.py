from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.responses import HTMLResponse

from model import WhisperModelService
from schemas import HealthResponse, TranscriptionResponse

servicio_modelo = WhisperModelService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    servicio_modelo.load_model()
    yield


app = FastAPI(
    title="Whisper Audio Transcription API",
    description="API para transcribir audio a texto usando Whisper Small.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """
<!doctype html>
<html lang="es">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Whisper Transcription API</title>
    <style>
      :root {
        color-scheme: light;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: #f6f7f9;
        color: #17202a;
      }
      body {
        margin: 0;
        min-height: 100vh;
        display: grid;
        place-items: center;
      }
      main {
        width: min(720px, calc(100vw - 32px));
        background: #ffffff;
        border: 1px solid #d9dee7;
        border-radius: 8px;
        padding: 28px;
        box-shadow: 0 12px 36px rgb(21 32 43 / 10%);
      }
      h1 {
        margin: 0 0 8px;
        font-size: 28px;
        line-height: 1.2;
      }
      p {
        margin: 0 0 20px;
        color: #566573;
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        align-items: center;
        margin-bottom: 16px;
      }
      button, select {
        height: 42px;
        border-radius: 6px;
        border: 1px solid #c8d0dc;
        background: #ffffff;
        color: #17202a;
        font-size: 15px;
        padding: 0 14px;
      }
      button {
        cursor: pointer;
        font-weight: 650;
      }
      button.primary {
        background: #1f6feb;
        border-color: #1f6feb;
        color: #ffffff;
      }
      button.danger {
        background: #c2413d;
        border-color: #c2413d;
        color: #ffffff;
      }
      button:disabled {
        cursor: not-allowed;
        opacity: 0.55;
      }
      .status {
        min-height: 34px;
        margin-bottom: 14px;
        color: #34495e;
        font-size: 14px;
        display: flex;
        align-items: center;
        gap: 10px;
      }
      .pulse {
        width: 12px;
        height: 12px;
        border-radius: 999px;
        background: #95a5a6;
      }
      .pulse.recording {
        background: #c2413d;
        box-shadow: 0 0 0 0 rgb(194 65 61 / 70%);
        animation: pulse 1.2s infinite;
      }
      @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgb(194 65 61 / 70%); }
        70% { box-shadow: 0 0 0 12px rgb(194 65 61 / 0%); }
        100% { box-shadow: 0 0 0 0 rgb(194 65 61 / 0%); }
      }
      textarea {
        width: 100%;
        min-height: 220px;
        resize: vertical;
        box-sizing: border-box;
        border-radius: 6px;
        border: 1px solid #c8d0dc;
        padding: 14px;
        font: 16px/1.5 ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
      }
      .meta {
        margin-top: 12px;
        color: #566573;
        font-size: 14px;
      }
      footer {
        margin-top: 20px;
        padding-top: 14px;
        border-top: 1px solid #e5e9f0;
        color: #566573;
        font-size: 14px;
        text-align: center;
      }
    </style>
  </head>
  <body>
    <main>
      <h1>Transcripcion por voz</h1>
      <p>Dar permiso a microfono, graba tu voz y envia el audio a Whisper Small.</p>

      <div class="controls">
        <select id="language">
          <option value="es">español</option>
          <option value="en">ingles</option>
          <option value="">detectar idioma</option>
        </select>
        <button id="startBtn" class="primary">Iniciar grabacion</button>
        <button id="stopBtn" class="danger" disabled>Detener y transcribir</button>
      </div>

      <div class="status">
        <span id="pulse" class="pulse"></span>
        <span id="status">listo para grabar</span>
      </div>
      <textarea id="result" placeholder="la transcripcion aparecera aqui..." readonly></textarea>
      <div id="meta" class="meta"></div>
      <footer>Trabajo de Arturo Eyck Tapia Ramos - UCSP</footer>
    </main>

    <script>
      const startBtn = document.getElementById("startBtn");
      const stopBtn = document.getElementById("stopBtn");
      const statusBox = document.getElementById("status");
      const pulse = document.getElementById("pulse");
      const resultBox = document.getElementById("result");
      const metaBox = document.getElementById("meta");
      const languageSelect = document.getElementById("language");

      let mediaRecorder;
      let chunks = [];

      startBtn.addEventListener("click", async () => {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          chunks = [];
          mediaRecorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
          mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) chunks.push(event.data);
          };
          mediaRecorder.onstop = async () => {
            stream.getTracks().forEach((track) => track.stop());
            await transcribeRecording();
          };
          mediaRecorder.start();
          startBtn.disabled = true;
          stopBtn.disabled = false;
          resultBox.value = "";
          metaBox.textContent = "";
          statusBox.textContent = "escuchando... puedes hablar ahora";
          pulse.classList.add("recording");
        } catch (error) {
          statusBox.textContent = "no se pudo acceder al micrófono";
          pulse.classList.remove("recording");
        }
      });

      stopBtn.addEventListener("click", () => {
        stopBtn.disabled = true;
        statusBox.textContent = "procesando audio...";
        pulse.classList.remove("recording");
        mediaRecorder.stop();
      });

      async function transcribeRecording() {
        const audioBlob = new Blob(chunks, { type: "audio/webm" });
        const formData = new FormData();
        formData.append("audio_file", audioBlob, "recording.webm");
        if (languageSelect.value) {
          formData.append("language", languageSelect.value);
        }

        try {
          const response = await fetch("/predict", {
            method: "POST",
            body: formData
          });
          const data = await response.json();
          if (!response.ok) {
            throw new Error(data.detail || "error al transcribir");
          }
          resultBox.value = data.transcription || "";
          metaBox.textContent = `idioma: ${data.detected_language || "n/a"} | inferencia: ${data.inference_time_ms} ms | duracion: ${data.duration_seconds || "n/a"} s`;
          statusBox.textContent = "transcripcion completada";
        } catch (error) {
          statusBox.textContent = error.message;
        } finally {
          pulse.classList.remove("recording");
          startBtn.disabled = false;
        }
      }
    </script>
  </body>
</html>
"""


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok" if servicio_modelo.is_loaded else "error",
        model_loaded=servicio_modelo.is_loaded,
        model_name=servicio_modelo.model_name,
        model_version=servicio_modelo.model_version,
        task=servicio_modelo.task,
    )


@app.post("/predict", response_model=TranscriptionResponse)
async def predict(
    audio_file: UploadFile = File(...),
    language: str | None = Form(default=None, min_length=2, max_length=5),
) -> TranscriptionResponse:
    if not servicio_modelo.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="the model is not loaded.",
        )

    try:
        resultado = await servicio_modelo.transcribe(audio_file, language)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return TranscriptionResponse(**resultado)
