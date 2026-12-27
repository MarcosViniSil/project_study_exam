from shared.ai.llm_providers.tokens.tokens_limit import LIMIT_TOKENS_PER_MODEL
from shared.ai.entities.messages_definition import MessageProviderDefinition
from shared.ai.entities.answer import Answer
from shared.ai.llm_providers.base import Agent
from shared.ai.llm_providers.deepseek import DeepSeek
from shared.ai.llm_providers.groq import Groq
from shared.ai.llm_providers.openai import OpenAI
from shared.config.get_env import get_env
import random
from shared.utils.logger import logger
import time
from litellm import token_counter

MIN_WAIT = 60
MAX_WAIT = 180

class AiOrchestrator:
    def __init__(self):
        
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
        try:
            total_tokens_input = self._get_total_input_tokens(system_prompt,user_prompt)
            model: Agent = self._get_model(total_tokens_input)
            
            random_sleep = random.randint(MIN_WAIT,MAX_WAIT)
            time.sleep(random_sleep)
            
            return model.chat(system_prompt,user_prompt)
        except Exception as e:
            logger.exception(f"The following error occurred when trying to use llm: {str(e)}")
            raise e
        finally:
            self.current += 1

    def _get_model(
        self,
        total_tokens: list[MessageProviderDefinition]
    ) -> Agent:
    
        N = len(self.models)
    
        for i in range(N):
            current_model = (self.current + i) % N
            model: Agent = self.models[current_model]
    
            if self._is_tokens_quantity_allowed(
                total_tokens,
                model.get_model_name()
            ):
                self.current = current_model
                return model
    
        logger.error(
            "The input tokens exceed all available models token limits"
        )
    
        raise ValueError(
            "The input tokens exceed all available models token limits"
        )

    def _is_tokens_quantity_allowed(self,total_tokens:list[MessageProviderDefinition],model_name: str) -> None:
        try:
            model_token_limit = LIMIT_TOKENS_PER_MODEL.get(model_name,None)
            if model_token_limit is None:
                logger.exception(f"The model {model_name} was not found in the list of tokens count")
                raise ValueError(f"The model {model_name} was not found in the list of tokens count")
            
            qtd_tokens = int(token_counter(model=model_name, messages=total_tokens))
            return qtd_tokens <= model_token_limit

        except Exception as e:
            logger.exception(f"The following error occurred when trying to count request tokens to model: {model_name}. Error: {str(e)}")
            raise e

    def _get_total_input_tokens(self,system_prompt: str,user_prompt: str) -> list[MessageProviderDefinition]:
        return  [MessageProviderDefinition(role="system", content=system_prompt), MessageProviderDefinition(role="user", content=user_prompt)]
        