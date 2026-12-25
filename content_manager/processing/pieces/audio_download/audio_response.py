from pydantic import BaseModel

class AudioResponse(BaseModel):
    video_id: str
    audio_path: str
    tracking_id: int | None