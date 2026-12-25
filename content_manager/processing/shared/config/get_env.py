import os
from dotenv import load_dotenv

load_dotenv()


def get_env(key: str, default: str = None) -> str:
    value = os.getenv(key)
    if not value and not default:
        raise ValueError(f"The value for the key {key} was not found")
    if not value and default:
        return default

    return value
