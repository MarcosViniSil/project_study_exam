from pydantic import BaseModel

class Answer(BaseModel):
    llm_response:str
    timestamp:str
    model_name: str