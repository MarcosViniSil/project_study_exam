from pydantic import BaseModel
from shared.config.get_env import get_env

class WhisperConfig(BaseModel):
    model_size: str
    language: str

def get_whisper_config() -> WhisperConfig:
    model_size = get_env("WHISPER_MODEL_SIZE", "tiny")
    language = get_env("WHISPER_LANGUAGE", "pt")

    return WhisperConfig(
        model_size=model_size,
        language=language,
    )