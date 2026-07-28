"""
Storage Service — uploads images to Supabase Storage.

Design decisions:
- Files are stored under a per-post prefix: `{post_id}/{filename}` OR a
  generic prefix `uploads/{uuid}.{ext}` when the caller doesn't know
  the post_id yet (typical: upload happens BEFORE the post is created).
- We use the ADMIN client so uploads bypass RLS on storage.objects.
  The route layer enforces auth before letting anyone hit this service.
- We return the public URL because the `post-images` bucket is public.
  If we later switch to a private bucket, we'd return a signed URL instead —
  the interface (returning a string URL) stays the same.

Interview-relevant: this is the same pattern as S3's presigned-upload
workflow, just simplified because Supabase manages the URL generation.
"""

import mimetypes
import uuid
from pathlib import Path
from typing import Optional

from src.config.settings import settings
from src.services.supabase_client import get_admin_client
from src.utils.logger import get_logger


logger = get_logger(__name__)


# Reject anything not in this whitelist. Keeps the bucket clean and
# prevents users from uploading .exe or other unwanted types.
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/gif",
}

# 10 MB hard limit (matches what we configured in the Supabase bucket)
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


class StorageService:
    """Handles file uploads to the Supabase Storage bucket."""

    def __init__(self):
        """Cache admin client and bucket handle at init."""
        self._client = get_admin_client()
        self._bucket_name = settings.SUPABASE_STORAGE_BUCKET

    def upload_image(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: Optional[str] = None,
        prefix: str = "uploads",
    ) -> str:
        """
        Upload an image and return its public URL.

        Args:
            file_bytes: Raw bytes of the image.
            filename: Original filename (used to derive extension).
            content_type: MIME type. Sniffed from filename if not provided.
            prefix: Folder-like prefix inside the bucket. Default 'uploads'.

        Returns:
            Public URL to the uploaded image.

        Raises:
            ValueError: If the file is too large or the MIME type isn't allowed.
            RuntimeError: If Supabase returns an unexpected response.
        """
        # ---- Validation ----------------------------------------------------
        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            raise ValueError(
                f"File too large: {len(file_bytes)} bytes > {MAX_FILE_SIZE_BYTES}"
            )

        mime = content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        if mime not in ALLOWED_MIME_TYPES:
            raise ValueError(
                f"Unsupported file type: {mime}. Allowed: {sorted(ALLOWED_MIME_TYPES)}"
            )

        # ---- Build a safe, unique storage path -----------------------------
        # We don't trust the original filename — someone could send `../../etc/passwd`.
        # Use a fresh UUID + the sniffed extension.
        ext = Path(filename).suffix.lower() or self._extension_from_mime(mime)
        storage_path = f"{prefix}/{uuid.uuid4()}{ext}"

        # ---- Upload --------------------------------------------------------
        logger.info(
            f"Uploading to bucket='{self._bucket_name}' path='{storage_path}' "
            f"size={len(file_bytes)} mime={mime}"
        )

        self._client.storage.from_(self._bucket_name).upload(
            path=storage_path,
            file=file_bytes,
            file_options={"content-type": mime, "upsert": "false"},
        )

        # ---- Fetch and return the public URL -------------------------------
        public_url = self._client.storage.from_(self._bucket_name).get_public_url(
            storage_path
        )

        logger.info(f"Upload complete → {public_url}")
        return public_url

    def _extension_from_mime(self, mime: str) -> str:
        """Fallback extension when the filename didn't carry one."""
        mapping = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "image/gif": ".gif",
        }
        return mapping.get(mime, "")