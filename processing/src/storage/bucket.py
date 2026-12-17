import boto3
from botocore.exceptions import ClientError
from botocore.config import Config

class LocalStackS3:
    def __init__(
        self,
        endpoint_url: str = "http://localhost.localstack.cloud:4566",
        aws_access_key_id: str = "test",
        aws_secret_access_key: str = "test",
        region_name: str = "us-east-1",
    ):
        self.s3 = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name,
            config=Config(s3={"addressing_style": "path"}), 
        )

    def create_bucket(self, bucket: str) -> bool:
        try:
            self.s3.create_bucket(Bucket=bucket)
            return True
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
                return True
            raise

    def write_object(self, bucket: str, key: str, content) -> bool:
        if isinstance(content, str):
            content = content.encode("utf-8")
        try:
            self.s3.put_object(Bucket=bucket, Key=key, Body=content)
            return True
        except ClientError as e:
            return False

    def read_object(self, bucket: str, key: str):
        try:
            resp = self.s3.get_object(Bucket=bucket, Key=key)
            data = resp["Body"].read().decode("utf-8")
            return data
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code == "NoSuchKey":
                print(f"[INFO] Objeto não encontrado: {key}")
                return None
            return None

    def list_objects(self, bucket: str, prefix: str = "") -> list[str]:
        try:
            paginator = self.s3.get_paginator("list_objects_v2")
            keys = []
            for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
                for obj in page.get("Contents", []):
                    keys.append(obj["Key"])
            return keys
        except ClientError as e:
            return []

    def list_buckets(self) -> list[str]:
        try:
            resp = self.s3.list_buckets()
            names = [b["Name"] for b in resp.get("Buckets", [])]
            return names
        except ClientError as e:
            return []

    def update_object(self, bucket: str, key: str, content) -> bool:
        try:
            exists = self.object_exists(bucket, key)
            if not exists:
                return False
            return self.write_object(bucket, key, content)
        except ClientError as e:
            return False

    def object_exists(self, bucket: str, key: str) -> bool:
        try:
            self.s3.head_object(Bucket=bucket, Key=key)
            return True
        except ClientError:
            return False

    def delete_object(self, bucket: str, key: str) -> bool:
        try:
            self.s3.delete_object(Bucket=bucket, Key=key)
            return True
        except ClientError as e:
            return False

    def delete_bucket(self, bucket: str, force: bool = False) -> bool:
        try:
            if force:
                for key in self.list_objects(bucket):
                    self.delete_object(bucket, key)
            self.s3.delete_bucket(Bucket=bucket)
            return True
        except ClientError as e:
            return False


bucket = LocalStackS3()
print(bucket.create_bucket("teste4"))