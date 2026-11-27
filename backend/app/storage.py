from typing import BinaryIO

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config import get_settings

settings = get_settings()

s3 = boto3.client(
    "s3",
    endpoint_url=settings.s3_endpoint,
    aws_access_key_id=settings.s3_access_key.get_secret_value(),
    aws_secret_access_key=settings.s3_secret_key.get_secret_value(),
    region_name=settings.s3_region,
    config=Config(signature_version="s3v4"),
)
BUCKET = settings.s3_bucket


def ensure_bucket() -> None:
    try:
        s3.head_bucket(Bucket=BUCKET)
    except ClientError:
        s3.create_bucket(Bucket=BUCKET)


def upload_pdf(fileobj: BinaryIO, key: str) -> None:
    s3.upload_fileobj(fileobj, BUCKET, key, ExtraArgs={"ContentType": "application/pdf"})


def download_pdf(key: str) -> bytes:
    return s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()


def delete_pdf(key: str) -> None:
    s3.delete_object(Bucket=BUCKET, Key=key)


def presigned_url(key: str, expires: int = 3600) -> str:
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=expires
    )
