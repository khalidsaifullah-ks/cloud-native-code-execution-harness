import asyncio
import os
import boto3
from botocore.exceptions import ClientError


def _s3_config() -> tuple[str, str, str, str]:
    endpoint = os.getenv("S3_ENDPOINT_URL")
    key_id = os.getenv("S3_ACCESS_KEY_ID")
    secret = os.getenv("S3_SECRET_ACCESS_KEY")
    bucket = os.getenv("S3_BUCKET_NAME")
    if not all([endpoint, key_id, secret, bucket]):
        raise RuntimeError(
            "Missing S3 env vars: S3_ENDPOINT_URL, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY, S3_BUCKET_NAME"
        )
    return endpoint, key_id, secret, bucket


def _client():
    endpoint, key_id, secret, _ = _s3_config()
    if "localhost" in endpoint or "127.0.0.1" in endpoint:
        no_proxy = os.environ.get("NO_PROXY", "")
        if "localhost" not in no_proxy:
            os.environ["NO_PROXY"] = ",".join(filter(None, [no_proxy, "localhost", "127.0.0.1"]))
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=key_id,
        aws_secret_access_key=secret,
    )


def _bucket() -> str:
    return _s3_config()[3]


def _ensure_bucket_sync() -> None:
    client = _client()
    bucket = _bucket()
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError:
        client.create_bucket(Bucket=bucket)


def _upload_sync(run_id: str, tar_bytes: bytes) -> str:
    key = f"runs/{run_id}/workspace.tar"
    _client().put_object(
        Bucket=_bucket(),
        Key=key,
        Body=tar_bytes,
        ContentType="application/x-tar",
    )
    return key


def _download_sync(archive_key: str) -> bytes:
    obj = _client().get_object(Bucket=_bucket(), Key=archive_key)
    return obj["Body"].read()


async def ensure_bucket() -> None:
    await asyncio.to_thread(_ensure_bucket_sync)


async def upload_archive(run_id: str, tar_bytes: bytes) -> str:
    return await asyncio.to_thread(_upload_sync, run_id, tar_bytes)


async def download_archive(archive_key: str) -> bytes:
    return await asyncio.to_thread(_download_sync, archive_key)
