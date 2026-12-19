from pydantic import BaseModel


class AudioTranscriptionResponse(BaseModel):
    video_id: str
    transcription_url: str
    tracking_id: int | None
