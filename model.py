from pathlib import Path
import os
import ssl
from tempfile import NamedTemporaryFile
from time import perf_counter

import certifi
import whisper
from fastapi import UploadFile


class WhisperModelService:
    model_name = "openai/whisper-small"
    model_size = "small"
    model_version = "1.0.0"
    task = "audio-transcription"
    max_file_size_mb = 25
    allowed_content_types = {
        "audio/mpeg",
        "audio/mp3",
        "audio/wav",
        "audio/x-wav",
        "audio/mp4",
        "audio/m4a",
        "audio/x-m4a",
        "audio/webm",
        "audio/ogg",
    }
    allowed_extensions = {".mp3", ".wav", ".m4a", ".mp4", ".webm", ".ogg"}

    def __init__(self) -> None:
        self.model = None

    @property
    def is_loaded(self) -> bool:
        return self.model is not None

    def load_model(self) -> None:
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())
        self.model = whisper.load_model(self.model_size)

    async def transcribe(self, audio_file: UploadFile, language: str | None) -> dict:
        if self.model is None:
            raise RuntimeError("the model is not loaded.")

        content = await audio_file.read()
        self._validate_audio(audio_file, len(content))

        suffix = Path(audio_file.filename or "").suffix.lower()
        with NamedTemporaryFile(delete=True, suffix=suffix) as temp_audio:
            temp_audio.write(content)
            temp_audio.flush()

            start = perf_counter()
            options = {"fp16": False}
            if language:
                options["language"] = language.lower()
            result = self.model.transcribe(temp_audio.name, **options)
            elapsed_ms = (perf_counter() - start) * 1000

        return {
            "transcription": result.get("text", "").strip(),
            "detected_language": result.get("language"),
            "inference_time_ms": round(elapsed_ms, 3),
            "duration_seconds": self._estimate_duration(result),
            "model_name": self.model_name,
            "model_version": self.model_version,
            "metadata": {
                "filename": audio_file.filename,
                "content_type": audio_file.content_type,
                "file_size_mb": round(len(content) / (1024 * 1024), 3),
                "language_hint": language,
            },
        }

    def _validate_audio(self, audio_file: UploadFile, file_size_bytes: int) -> None:
        if not audio_file.filename:
            raise ValueError("audio filename is required.")

        extension = Path(audio_file.filename).suffix.lower()
        if extension not in self.allowed_extensions:
            raise ValueError(f"unsupported audio extension: {extension}")

        if audio_file.content_type not in self.allowed_content_types:
            raise ValueError(f"unsupported content type: {audio_file.content_type}")

        max_bytes = self.max_file_size_mb * 1024 * 1024
        if file_size_bytes <= 0:
            raise ValueError("audio file is empty.")
        if file_size_bytes > max_bytes:
            raise ValueError(f"audio file exceeds {self.max_file_size_mb} mb.")

    def _estimate_duration(self, result: dict) -> float | None:
        segments = result.get("segments") or []
        if not segments:
            return None
        return round(float(segments[-1].get("end", 0.0)), 3)
