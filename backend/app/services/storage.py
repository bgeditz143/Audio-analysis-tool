"""AWS S3 object storage for raw audio.

Uses standard AWS credentials. If S3_ENDPOINT is set (e.g. a local MinIO for
dev), it is honored; otherwise boto3 talks to real AWS S3.
"""
import boto3
from botocore.client import Config

from app.core.config import settings


def _client():
    kwargs = {
        "region_name": settings.S3_REGION,
        "config": Config(signature_version="s3v4"),
    }
    if settings.AWS_ACCESS_KEY_ID:
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
    if settings.S3_ENDPOINT:
        kwargs["endpoint_url"] = settings.S3_ENDPOINT
    return boto3.client("s3", **kwargs)


_s3 = _client()


def ensure_bucket() -> None:
    """No-op safety check; on real AWS the bucket should be pre-created via IaC."""
    try:
        _s3.head_bucket(Bucket=settings.S3_BUCKET)
    except Exception:  # noqa: BLE001
        params = {"Bucket": settings.S3_BUCKET}
        if settings.S3_REGION != "us-east-1":
            params["CreateBucketConfiguration"] = {"LocationConstraint": settings.S3_REGION}
        _s3.create_bucket(**params)


def upload_bytes(key: str, data: bytes, content_type: str) -> None:
    _s3.put_object(Bucket=settings.S3_BUCKET, Key=key, Body=data,
                   ContentType=content_type, ServerSideEncryption="AES256")


def download_bytes(key: str) -> bytes:
    return _s3.get_object(Bucket=settings.S3_BUCKET, Key=key)["Body"].read()


def presigned_url(key: str, expires: int = 3600) -> str:
    return _s3.generate_presigned_url(
        "get_object", Params={"Bucket": settings.S3_BUCKET, "Key": key}, ExpiresIn=expires
    )
