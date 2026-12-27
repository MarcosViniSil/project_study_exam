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
        self.current = 2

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
            model: Agent = self.models[3]
            logger.debug(f"model name {model.get_model_name}")

            if self._is_tokens_quantity_allowed(
                total_tokens,
                model.get_model_name()
            ):
                self.current = current_model
                logger.info(f"[MODEL_SELECTED] Selected model: {model.get_model_name()}")
                
                return model

        logger.error(
            "The input tokens exceed all available models token limits"
        )

        raise ValueError(
            "The input tokens exceed all available models token limits"
        )

    def _is_tokens_quantity_allowed(
        self,
        total_tokens: list[MessageProviderDefinition],
        model_name: str
    ) -> bool:
        try:
            model_token_limit = LIMIT_TOKENS_PER_MODEL.get(model_name, None)

            if model_token_limit is None:
                logger.error(
                    f"[TOKEN_VALIDATION] Model not found: {model_name}"
                )
                raise ValueError(
                    f"The model {model_name} was not found in the list of tokens count"
                )

            qtd_tokens = int(
                token_counter(
                    model=model_name,
                    messages=total_tokens
                )
            )

            if qtd_tokens > model_token_limit:
                logger.warning(
                    f"[TOKEN_LIMIT_EXCEEDED] "
                    f"Model: {model_name} | "
                    f"Input tokens: {qtd_tokens} | "
                    f"Token limit: {model_token_limit} | "
                    f"Exceeded by: {qtd_tokens - model_token_limit} tokens"
                )
                return False

            logger.info(
                f"[TOKEN_VALIDATION_SUCCESS] "
                f"Model: {model_name} | "
                f"Input tokens: {qtd_tokens} | "
                f"Token limit: {model_token_limit} | "
                f"Remaining capacity: {model_token_limit - qtd_tokens} tokens"
            )

            return True

        except Exception as e:
            logger.exception(
                f"[TOKEN_VALIDATION_ERROR] "
                f"Error counting request tokens for model: {model_name}. "
                f"Error: {str(e)}"
            )
            raise

    def _get_total_input_tokens(self,system_prompt: str,user_prompt: str) -> list[MessageProviderDefinition]:
        return  [MessageProviderDefinition(role="system", content=system_prompt), MessageProviderDefinition(role="user", content=user_prompt)]
        