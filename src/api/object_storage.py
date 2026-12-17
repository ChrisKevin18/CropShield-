import os
from threading import Lock

from botocore.exceptions import BotoCoreError, ClientError


class PrivateObjects:
    """Persistent object data. The bucket is private and never serves a public URL."""

    def __init__(self):
        self.client = None
        self.lock = Lock()
        self.bucket = os.getenv("CROPSHIELD_S3_BUCKET")
        self.endpoint = os.getenv("CROPSHIELD_S3_ENDPOINT")

    def connection(self):
        with self.lock:
            if self.client is None:
                import boto3
                from botocore.config import Config

                key = os.getenv("CROPSHIELD_S3_ACCESS_KEY")
                secret = os.getenv("CROPSHIELD_S3_SECRET_KEY")
                if not self.bucket or not (self.endpoint or "").startswith("https://") or not key or not secret:
                    raise OSError("Private object storage is not configured.")
                self.client = boto3.client("s3", endpoint_url=self.endpoint,
                    region_name=os.getenv("CROPSHIELD_S3_REGION", "auto"),
                    aws_access_key_id=key, aws_secret_access_key=secret,
                    config=Config(signature_version="s3v4", connect_timeout=4, read_timeout=20,
                                  retries={"total_max_attempts": 2}, s3={"addressing_style":"path"}))
            return self.client

    def put(self, key, data, media_type):
        try:
            self.connection().put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=media_type)
        except (ClientError, BotoCoreError):
            raise OSError("Object upload failed.") from None

    def get(self, key, limit):
        try:
            result=self.connection().get_object(Bucket=self.bucket, Key=key)
            with result["Body"] as stream:
                if result["ContentLength"] > limit:
                    raise ValueError("Stored asset exceeds its limit.")
                return stream.read(limit+1)
        except ClientError as exc:
            if exc.response["Error"]["Code"] in {"NoSuchKey","404","NotFound"}:
                raise FileNotFoundError(key) from None
            raise OSError("Object read failed.") from None
        except BotoCoreError:
            raise OSError("Object read failed.") from None

    def size(self,key):
        try:
            return self.connection().head_object(Bucket=self.bucket,Key=key)["ContentLength"]
        except ClientError as exc:
            if exc.response["Error"]["Code"] in {"NoSuchKey","404","NotFound"}:
                raise FileNotFoundError(key) from None
            raise OSError("Object metadata unavailable.") from None
        except BotoCoreError:
            raise OSError("Object metadata unavailable.") from None

    def download(self,key):
        try:
            return self.connection().generate_presigned_url(
                "get_object",Params={"Bucket":self.bucket,"Key":key},ExpiresIn=45)
        except (ClientError,BotoCoreError):
            raise OSError("Could not authorize image download.") from None

    def delete(self,key):
        try:
            self.connection().delete_object(Bucket=self.bucket,Key=key)
        except (ClientError,BotoCoreError):
            raise OSError("Object cleanup failed.") from None
