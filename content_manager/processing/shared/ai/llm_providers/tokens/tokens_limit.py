# This tells the limit of tokens per request

LIMIT_TOKENS_PER_MODEL:dict[str, int]= [
    {
        "model_name":"deepseek-chat",
        "tokens_per_request_limit":1_000_000
    },
    {
        "model_name":"nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b",
        "tokens_per_request_limit":1_000_000
    },
    {
        "model_name":"openai-gpt-5.6-luna",
        "tokens_per_request_limit":1_000_000
    }, 
    {
        "model_name":"groq/openai/gpt-oss-120b-1",
        "tokens_per_request_limit":8_000
    }, 
    {
        "model_name":"groq/openai/gpt-oss-120b-2",
        "tokens_per_request_limit":8_000
    }, 
    {
        "model_name":"groq/openai/gpt-oss-120b-3",
        "tokens_per_request_limit":8_000
    }, 
]