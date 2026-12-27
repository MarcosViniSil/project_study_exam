# This tells the limit of tokens per request

LIMIT_TOKENS_PER_MODEL: dict[str, int] = {
    "deepseek-chat": 1_000_000,
    
    "nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b": 1_000_000,
    
    "openai-gpt-5.6-luna": 1_000_000,
    
    "groq/openai/gpt-oss-120b-1": 8_000,
    
    "groq/openai/gpt-oss-120b-2": 8_000,
    
    "groq/openai/gpt-oss-120b-3": 8_000,
}