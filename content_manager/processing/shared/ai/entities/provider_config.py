from pydantic import BaseModel

class ProviderConfig(BaseModel):
    url:str
    model_name: str
    temperature: float | None = 0.7
    top_p: float | None = 1
    reasoning_effort: str | None = "medium"