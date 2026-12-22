from datetime import datetime

from processing.shared.ai.caller.openai_caller import OpenAiCaller
from processing.shared.ai.entities.answer import Answer
from processing.shared.ai.entities.messages_definition import MessageProviderDefinition
from processing.shared.ai.entities.provider_config import ProviderConfig
from shared.ai.llm_providers.base import Agent
from processing.shared.config.get_env import get_env
from processing.src.exception.application import DomainException


class Nvidia(Agent):
    def __init__(self, nvidia_api_key_name: str):
        self.api_key = get_env(nvidia_api_key_name)

        self.config = ProviderConfig(url="https://integrate.api.nvidia.com/v1",api_key=self.api_key ,model_name="nvidia/nemotron-3-ultra-550b-a55b")


    def chat(self, system_prompt: str, user_prompt: str) -> Answer:
        if not system_prompt or not user_prompt:
            raise DomainException("Either system_prompt or user_prompt is null")
        
        messages: list[MessageProviderDefinition] = [MessageProviderDefinition(role="system", content=system_prompt), MessageProviderDefinition(role="user", content=user_prompt)]

        self.caller = OpenAiCaller(self.config,messages)
        llm_response = self.caller.chat()

        now = datetime.now()

        return Answer(model_name=self.config.model_name, llm_response=llm_response,timestamp=now.strftime("%d/%m/%Y %H:%M"))