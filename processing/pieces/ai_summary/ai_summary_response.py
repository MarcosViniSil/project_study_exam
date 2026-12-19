from pydantic import BaseModel

class AiSummaryResponse(BaseModel):
    video_id: str
    summary_path: str
    tracking_id: int | None