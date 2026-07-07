from pydantic import BaseModel, Field


class TranscriptionResponse(BaseModel):
    transcription: str
    detected_language: str | None
    inference_time_ms: float
    duration_seconds: float | None
    model_name: str
    model_version: str
    metadata: dict[str, str | int | float | None]


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])
    model_loaded: bool
    model_name: str
    model_version: str
    task: str
