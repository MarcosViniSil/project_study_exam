from datetime import datetime

from shared.ai.caller.openai_caller import OpenAiCaller
from shared.ai.entities.answer import Answer
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.provider_config import ProviderConfig
from shared.ai.llm_providers.base import Agent
from shared.config.get_env import get_env
from src.exception.application import DomainException
from shared.utils.logger import DailyLogger

logger = DailyLogger("video_study")

class Nvidia(Agent):
    def __init__(self):
        self.api_key = get_env("NVIDIA_API_KET")

        self.config = ProviderConfig(url="https://integrate.api.nvidia.com/v1",api_key=self.api_key ,model_name="nvidia/nemotron-3-ultra-550b-a55b")


    def chat(self, system_prompt: str, user_prompt: str) -> Answer:
        if not system_prompt or not user_prompt:
            raise DomainException("Either system_prompt or user_prompt is null")

        logger.info("Using model nvidia/nemotron-3-ultra-550b-a55b to generating response")
        
        messages: list[MessageProviderDefinition] = [MessageProviderDefinition(role="system", content=system_prompt), MessageProviderDefinition(role="user", content=user_prompt)]

        self.caller = OpenAiCaller(self.config,messages)
        llm_response = self.caller.chat()

        now = datetime.now()

        return Answer(model_name=self.config.model_name, llm_response=llm_response,timestamp=now.strftime("%d/%m/%Y %H:%M"))