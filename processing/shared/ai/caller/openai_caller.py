from openai import OpenAI
from shared.ai.caller.base_caller import BaseCaller
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.provider_config import ProviderConfig

class OpenAiCaller(BaseCaller):
    def __init__(self,config: ProviderConfig,messages: list[MessageProviderDefinition] = [], params: dict | None = None):
      self.config   = config
      self.messages = messages
      self.params   = params

    def chat(self):
        client = OpenAI(
            base_url = self.config.url,
            api_key="sk-minha-chave-mestra"
        )
        params = {
            "model": self.config.model_name,
            "messages": self.messages,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "stream": False,
            "reasoning_effort": self.config.reasoning_effort,
        }
        print("self.config.reasoning_effort ",self.config.reasoning_effort)

        filtered_params = {k: v for k, v in params.items() if v is not None}

        print("filtered_params ",filtered_params)

        completion = client.chat.completions.create(**filtered_params)
        print("completion ",completion)
        return completion.choices[0].message.content
