from shared.ai.llm_providers.nvida import Nvidia
from shared.ai.entities.answer import Answer
from shared.ai.llm_providers.base import Agent
from shared.ai.llm_providers.deepseek import DeepSeek
from shared.ai.llm_providers.groq import Groq
from shared.ai.llm_providers.openai import OpenAI
from shared.config.get_env import get_env
from shared.utils.logger import DailyLogger
import random
import time

MIN_WAIT = 60
MAX_WAIT = 180

logger = DailyLogger("video_study")

class AiOrchestrator:
    def __init__(self, current_model: int):
        self.current_model = current_model
        i = 1
        MAX_ITERATIONS = int(get_env("MAX_GROQ_INSTANCES", "10"))
        groq_models: list[str] = []
        
        while(i < MAX_ITERATIONS):
            guess = f"LITE_LLM_GROQ_MODEL_{i}"
            try:
                value = get_env(guess)
                groq_models.append(value)
            except Exception as e:
                break

            i += 1

        groq_instances:list[Agent] = []
        for model_name in groq_models:
            groq_instances.append(Groq(model_name))
        
        providers:list[Agent] = [DeepSeek(),OpenAI()]
        providers.extend(groq_instances)

        rounds_dict = {i: provider for i, provider in enumerate(providers)}
        
        self.models = rounds_dict
        self.current = random.choice(range(len(self.models)))

    def chat_llm(self, system_prompt: str, user_prompt: str) -> Answer:
        current_model = self.current_model
        if current_model is None:
            N = len(self.models)
            current_model = self.current % N

        try:
            model: Agent = self.models[current_model]
            
            random_sleep = random.randint(MIN_WAIT,MAX_WAIT)
            #time.sleep(random_sleep)
            
            return model.chat(system_prompt,user_prompt)
        except Exception as e:
            logger.exception(f"The following error occurred when trying to use llm: {str(e)}")
            raise e
        finally:
            self.current += 1
    