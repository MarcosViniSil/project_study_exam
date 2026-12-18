from processing.shared.config.get_env import get_env

def get_connection_url():
    user = get_env("POSTGRESS_USER")
    password = get_env("POSTGRESS_PASSWORD")
    host = get_env("POSTGRESS_HOST")
    port = get_env("POSTGRESS_PORT")
    database = get_env("POSTGRESS_DATABASE")

    return  f"postgresql://{user}:{password}@{host}:{port}/{database}"