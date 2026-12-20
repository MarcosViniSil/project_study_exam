from abc import ABC, abstractmethod

from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.provider_config import ProviderConfig
from shared.ai.entities.answer import Answer

class BaseCaller(ABC):
    @abstractmethod
    def chat(self,config: ProviderConfig,messages: list[MessageProviderDefinition] = [], params: dict | None = None) -> Answer:
        pass