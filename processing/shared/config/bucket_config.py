from processing.shared.config.get_env import get_env
from pydantic import BaseModel

class BucketConfig(BaseModel):
    endpoint_url: str
    aws_access_key_id: str
    aws_secret_access_key: str
    region_name: str

def get_bucket_config() -> BucketConfig:
    endpoint_url = get_env("BUCKET_ENDPOINT_URL","http://localhost.localstack.cloud:4566")
    aws_access_key_id = get_env("BUCKET_AWS_ACCESS_KEY_ID","test")
    aws_secret_access_key = get_env("BUCKET_SECRET_ACCESS_KEY","test")
    region_name = get_env("BUCKET_REGION_NAME","us-east-1")

    return BucketConfig(endpoint_url=endpoint_url,
                        aws_access_key_id=aws_access_key_id,
                        aws_secret_access_key=aws_secret_access_key,
                        region_name=region_name)