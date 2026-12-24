from pydantic import BaseModel

class ProcessingResponse(BaseModel):
    video_id:str
    audio_path:str
    transcription_path: str
    summary_path: str
    questions_path: str