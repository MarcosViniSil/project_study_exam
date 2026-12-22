from pydantic import BaseModel

class AiQuestionsResponse(BaseModel):
    video_id: str
    questions_path: str
    tracking_id: int | None