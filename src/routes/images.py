"""
Image upload endpoint.

Multipart flow:
    1. Frontend picks image file(s) in the browser
    2. Frontend POSTs each file as multipart/form-data to /images
    3. Backend uploads to Supabase Storage and returns the public URL
    4. Frontend collects URLs and later includes them in POST /posts

Multiple files can be uploaded in one request via the `files` field
(repeat the field name once per file — standard multipart behavior).
"""

from typing import List

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from src.services.storage_service import StorageService
from src.utils.logger import get_logger
from typing import Annotated, List



logger = get_logger(__name__)


router = APIRouter(prefix="/images", tags=["images"])


# Single service instance — safe to reuse across requests
_service = StorageService()


# ---------------------------------------------------------------------------
# Response shape
# ---------------------------------------------------------------------------
class ImageUploadResponse(BaseModel):
    """
    Response for the image upload endpoint.

    Returns URLs in the same order as the uploaded files. The frontend
    uses these URLs to populate `image_urls` when creating a post.
    """

    urls: List[str]
    count: int


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@router.post(
    "",
    response_model=ImageUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload one or more images",
)
async def upload_images(
    files: Annotated[list[UploadFile], File(...)]
) -> ImageUploadResponse:
    """
    Upload one or more images to Supabase Storage.

    Each file is validated (size, MIME type), stored under a UUID path,
    and its public URL is returned in the same order as the input files.
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one file is required",
        )

    urls: List[str] = []
    for upload in files:
        try:
            data = await upload.read()
            url = _service.upload_image(
                file_bytes=data,
                filename=upload.filename or "unnamed",
                content_type=upload.content_type,
            )
            urls.append(url)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{upload.filename}: {e}",
            )
        except Exception as e:
            logger.exception(f"Upload failed for {upload.filename}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Upload failed for {upload.filename}: {e}",
            )

    return ImageUploadResponse(urls=urls, count=len(urls))