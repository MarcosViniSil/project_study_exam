from openai import OpenAI
from shared.ai.caller.base_caller import BaseCaller
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.provider_config import ProviderConfig

class OpenAiCaller(BaseCaller):
    def __init__(self,config: ProviderConfig,messages: list[MessageProviderDefinition] = [], params: dict | None = None):
      self.config = config
      self.messages = messages
      self.params = params

    def chat(self):
        print("self.config.url, ",self.config.url,)
        client = OpenAI(
            base_url = self.config.url,
            api_key = self.config.api_key
        )

        completion = client.chat.completions.create(
          model=self.config.model_name,
          messages=self.messages,
          temperature=self.config.temperature,
          top_p=self.config.top_p,
          stream=False, 
          reasoning_effort=self.config.reasoning_effort,
        )

        return completion.choices[0].message.content
