import os
import aiofiles
from typing import Optional, BinaryIO
from app.config.settings import settings
from app.utils.logger import logger

class StorageService:
    def __init__(self):
        self.upload_dir = settings.UPLOAD_DIR
        os.makedirs(self.upload_dir, exist_ok=True)
        self.s3_client = None

        if settings.USE_S3 and settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY and settings.AWS_BUCKET_NAME:
            try:
                import boto3
                self.s3_client = boto3.client(
                    "s3",
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                    region_name=settings.AWS_REGION
                )
                logger.info(f"Connected to AWS S3 bucket: {settings.AWS_BUCKET_NAME}")
            except Exception as e:
                logger.warning(f"Could not initialize S3 client: {e}. Falling back to local storage.")

    def save_file_sync(self, filename: str, content: bytes) -> str:
        """Saves file to local disk or S3 and returns file path."""
        # Sanitize filename
        safe_name = os.path.basename(filename)
        local_path = os.path.join(self.upload_dir, safe_name)

        with open(local_path, "wb") as f:
            f.write(content)

        if self.s3_client and settings.AWS_BUCKET_NAME:
            try:
                s3_key = f"documents/{safe_name}"
                self.s3_client.upload_file(local_path, settings.AWS_BUCKET_NAME, s3_key)
                logger.info(f"Uploaded {safe_name} to S3 bucket {settings.AWS_BUCKET_NAME}")
                return f"s3://{settings.AWS_BUCKET_NAME}/{s3_key}"
            except Exception as e:
                logger.error(f"S3 upload failed: {e}. Keeping local path.")

        return local_path

    def delete_file(self, file_path: str):
        """Removes file from local storage or S3."""
        if file_path.startswith("s3://") and self.s3_client:
            try:
                parts = file_path.replace("s3://", "").split("/", 1)
                if len(parts) == 2:
                    bucket, key = parts
                    self.s3_client.delete_object(Bucket=bucket, Key=key)
            except Exception as e:
                logger.error(f"Failed to delete S3 file {file_path}: {e}")
        elif os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                logger.error(f"Failed to delete local file {file_path}: {e}")

storage_service = StorageService()
