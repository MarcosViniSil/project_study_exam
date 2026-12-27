from abc import ABC, abstractmethod

from shared.ai.entities.answer import Answer

class Agent(ABC):
    @abstractmethod
    def chat(self, system_prompt: str, user_prompt: str) -> Answer:
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        pass