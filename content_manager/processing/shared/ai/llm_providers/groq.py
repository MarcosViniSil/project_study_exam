from datetime import datetime

from shared.ai.caller.openai_caller import OpenAiCaller
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.provider_config import ProviderConfig
from shared.exception.application import DomainException
from shared.ai.entities.answer import Answer
from shared.ai.llm_providers.base import Agent
from shared.config.get_env import get_env
from shared.utils.logger import DailyLogger
from shared.utils.logger import logger

class Groq(Agent):
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.lite_llm_endpoint = get_env("LITE_LLM_ENDPOINT","http://localhost:4000/v1")
        self.config = ProviderConfig(url=self.lite_llm_endpoint,model_name=self.model_name)

    def chat(self, system_prompt: str, user_prompt: str) -> Answer:
        if not system_prompt or not user_prompt:
            raise DomainException("Either system_prompt or user_prompt is null")

        logger.info("Using model openai/gpt-oss-120b(GROQ) to generating response")
        
        messages: list[MessageProviderDefinition] = [MessageProviderDefinition(role="system", content=system_prompt), MessageProviderDefinition(role="user", content=user_prompt)]

        self.caller = OpenAiCaller(self.config,messages)
        llm_response = self.caller.chat()

        now = datetime.now()

        return Answer(model_name=self.config.model_name, llm_response=llm_response,timestamp=now.strftime("%d/%m/%Y %H:%M"))

    def get_model_name(self) -> str:
        return self.model_name


