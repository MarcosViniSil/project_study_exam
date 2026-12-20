import requests
from shared.ai.caller.base_caller import BaseCaller
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.provider_config import ProviderConfig

class RestCaller(BaseCaller):
    def __init__(self,config: ProviderConfig,messages: list[MessageProviderDefinition], params: dict | None = None):
        self.config = config
        self.messages = messages
        self.params = params

    def chat(self):
        headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Accept": "application/json",
        }
        
        payload = {
            "model": self.config.model_name,
            "messages": [
                {"role": m.role, "content": m.content}
                for m in self.messages
            ],
            **self.params,
        }

        print("payload ",payload)

        response = requests.post(
            self.config.url,
            headers=headers,
            json=payload,
            timeout=120,
        )

        response.raise_for_status()
        return response.json()
