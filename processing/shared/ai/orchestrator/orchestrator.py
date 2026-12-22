from shared.ai.entities.answer import Answer
from shared.ai.llm_providers.base import Agent
from shared.ai.llm_providers.deepseek import DeepSeek
from shared.ai.llm_providers.groq import Groq
from shared.ai.llm_providers.openai import OpenAI
from shared.config.get_env import get_env
import random

class AiOrchestrator:
    def __init__(self):
        i = 1
        MAX_ITERATIONS = int(get_env("MAX_GROQ_INSTANCES", "10"))
        groq_keys: list[str] = []
        
        while(i < MAX_ITERATIONS):
            guess = f"GROK_KEY_{i}"
            try:
                value = get_env(guess)
                groq_keys.append(value)
            except Exception as e:
                break

            i += 1

        groq_instances:list[Agent] = []
        for key in groq_keys:
            groq_instances.append(Groq(key))
        
        providers:list[Agent] = [DeepSeek(),OpenAI()]
        providers.extend(groq_instances)

        rounds_dict = {i: provider for i, provider in enumerate(providers)}
        
        self.models = rounds_dict
        self.current = random.choice(range(len(self.models)))

    def chat_llm(self, system_prompt: str, user_prompt: str) -> Answer:
        N = len(self.models)
        current_model = self.current % N

        try:
            model: Agent = self.models[current_model]
            print("model ",model)
            return model.chat(system_prompt,user_prompt)
        finally:
            self.current += 1
    