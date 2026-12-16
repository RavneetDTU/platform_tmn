from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import boto3
from botocore.client import Config

from app.config import settings

logger = logging.getLogger("tmn")

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "audio/mpeg": ".mp3",
    "audio/ogg": ".ogg",
}


def get_s3_client() -> Any:
    endpoint = settings.r2_endpoint()
    if not endpoint:
        raise RuntimeError("R2 endpoint is not configured")
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def presign_put(key: str, content_type: str, expires_in: Optional[int] = None) -> str:
    client = get_s3_client()
    url = client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.r2_bucket,
            "Key": key,
            "ContentType": content_type,
        },
        ExpiresIn=expires_in or settings.presign_expires_seconds,
    )
    logger.info("presigned put key_suffix=%s", key.split("/")[-1])
    return url


def presign_get(key: str, expires_in: Optional[int] = None) -> str:
    client = get_s3_client()
    url = client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.r2_bucket, "Key": key},
        ExpiresIn=expires_in or settings.presign_expires_seconds,
    )
    logger.info("presigned get key_suffix=%s", key.split("/")[-1])
    return url


def extension_for_content_type(content_type: str) -> Optional[str]:
    base = content_type.lower().strip().split(";", 1)[0].strip()
    return ALLOWED_CONTENT_TYPES.get(base)


def put_bytes(key: str, body: bytes, content_type: str) -> None:
    client = get_s3_client()
    client.put_object(
        Bucket=settings.r2_bucket,
        Key=key,
        Body=body,
        ContentType=content_type,
    )
    logger.info("stored object")


def validate_upload(content_type: str, size: int) -> Dict[str, str]:
    ext = extension_for_content_type(content_type)
    if not ext:
        raise ValueError(
            "content_type must be image/jpeg, image/png, image/webp, audio/mpeg, or audio/ogg"
        )
    if size > settings.upload_max_bytes:
        raise ValueError("file too large")
    if size < 1:
        raise ValueError("invalid size")
    return {"ext": ext}
