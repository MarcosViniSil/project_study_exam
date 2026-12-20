from pydantic import BaseModel

class MessageProviderDefinition(BaseModel):
    role:str
    content:str