from pydantic import BaseModel

class ProviderConfig(BaseModel):
    url:str
    api_key:str
    model_name: str
    temperature: float = 0.7
    top_p: float = 1
    reasoning_effort: str = "medium"