#!/usr/bin/env python3
"""
Backblaze B2 Cloud Storage Engine (S3 Compatible Protocol)
Memuat naik fail MP3 yang siap ke B2 Bucket secara automatik.
"""

import os
from pathlib import Path
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()


class B2Storage:
    def __init__(self):
        # Membaca konfigurasi B2 secara dinamik daripada .env / secrets
        self.bucket_name = (
            os.getenv("B2_ACC2_BUCKET_NAME") 
            or os.getenv("B2_BUCKET_NAME") 
            or ""
        ).strip().strip('"')
        
        self.endpoint = (
            os.getenv("B2_ACC2_S3_API_ENDPOINT") 
            or os.getenv("B2_S3_API_ENDPOINT") 
            or "s3.us-east-005.backblazeb2.com"
        ).strip().strip('"')
        
        self.key_id = (
            os.getenv("B2_ACC2_KEY_ID") 
            or os.getenv("B2_KEY_ID") 
            or ""
        ).strip().strip('"')
        
        self.app_key = (
            os.getenv("B2_ACC2_APPLICATION_KEY") 
            or os.getenv("B2_APPLICATION_KEY") 
            or ""
        ).strip().strip('"')

        self.s3_client = None
        if self.key_id and self.app_key:
            endpoint_url = f"https://{self.endpoint}" if not self.endpoint.startswith("http") else self.endpoint
            self.s3_client = boto3.client(
                "s3",
                endpoint_url=endpoint_url,
                aws_access_key_id=self.key_id,
                aws_secret_access_key=self.app_key,
                config=Config(signature_version="s3v4")
            )

    def is_configured(self) -> bool:
        """Memastikan maklumat persekitaran B2 mencukupi."""
        return bool(self.s3_client and self.bucket_name)

    def upload_file(self, local_path: Path, remote_folder: str = "songs") -> tuple[bool, str]:
        """Memuat naik fail MP3 ke Backblaze B2."""
        if not self.is_configured():
            return False, "Konfigurasi Backblaze B2 tidak lengkap dalam pembolehubah persekitaran."

        if not local_path.exists():
            return False, f"Fail tempatan '{local_path}' tidak dijumpai."

        remote_key = f"{remote_folder}/{local_path.name}"

        try:
            print(f"☁️  [B2 STORAGE] Memuat naik {local_path.name} ke bucket '{self.bucket_name}'...")
            self.s3_client.upload_file(
                str(local_path),
                self.bucket_name,
                remote_key,
                ExtraArgs={"ContentType": "audio/mpeg"}
            )
            # URL format muat turun Backblaze B2
            public_url = f"https://{self.bucket_name}.{self.endpoint}/{remote_key}"
            return True, public_url

        except ClientError as e:
            return False, f"Ralat B2 S3 Client: {e}"
        except Exception as e:
            return False, f"Ralat Muat Naik B2: {e}"


b2_storage = B2Storage()