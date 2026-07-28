"""
Post data models — Pydantic classes that define the shape of
requests and responses for the posts endpoints.

Three model roles:
- PostCreate  — incoming payload for POST /posts (what the frontend sends)
- PostUpdate  — incoming payload for PATCH /posts/{id} (partial update)
- PostResponse — outgoing payload for GET / POST responses (what the API returns)

Separating request and response models is a deliberate pattern:
- Prevents leaking internal fields (like row versions, secrets)
- Allows different validation rules for input vs output
- Same convention as Spring Boot's Request/Response DTOs
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# =============================================================================
# Allowed values — matches the CHECK constraint on the posts table
# =============================================================================
ALLOWED_STATUS = {"pending", "processing", "done", "failed"}
ALLOWED_TOPICS = {"investing", "ai", "life", "other"}


# =============================================================================
# Request models (what the frontend sends)
# =============================================================================
class PostCreate(BaseModel):
    """
    Payload for creating a new post.

    The frontend fills this from the intake form and POSTs to /posts.
    Only the fields the user provides — the backend fills in the rest
    (id, status, timestamps, created_by from JWT).
    """

    text_content: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="The post body — the actual text content.",
    )
    links: list[str] = Field(
        default_factory=list,
        description="URLs referenced in the post.",
    )
    image_urls: list[str] = Field(
        default_factory=list,
        description=(
            "URLs of images already uploaded to Supabase Storage. "
            "Frontend uploads images first, then sends the URLs here."
        ),
    )
    date_posted: Optional[datetime] = Field(
        None,
        description="When the post was originally shared. Optional.",
    )
    topic: str = Field(
        default="investing",
        description="Category — investing / ai / life / other.",
    )

    def normalized_topic(self) -> str:
        """Return the topic lowercased and validated against allowed set."""
        topic = self.topic.strip().lower()
        return topic if topic in ALLOWED_TOPICS else "other"


class PostUpdate(BaseModel):
    """
    Payload for partial updates via PATCH /posts/{id}.

    Every field is optional — only provided fields are updated.
    Used by the AI pipeline to mark posts as processing / done / failed.
    """

    text_content: Optional[str] = None
    links: Optional[list[str]] = None
    image_urls: Optional[list[str]] = None
    topic: Optional[str] = None
    status: Optional[str] = None
    generated_script: Optional[str] = None
    youtube_url: Optional[str] = None
    error_message: Optional[str] = None


# =============================================================================
# Response models (what the API returns)
# =============================================================================
class PostResponse(BaseModel):
    """
    Full post record as returned by the API.

    Mirrors the posts table schema. Used for GET responses and
    the response of a successful POST.
    """

    id: UUID
    text_content: str
    links: list[str]
    image_urls: list[str]
    topic: str
    status: str
    date_posted: Optional[datetime] = None
    generated_script: Optional[str] = None
    youtube_url: Optional[str] = None
    error_message: Optional[str] = None
    created_by: Optional[UUID] = None
    processed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class PostListResponse(BaseModel):
    """
    Wrapper for the GET /posts endpoint.

    Wrapping the array in an object (instead of returning a bare array)
    makes it easy to add metadata later (pagination, filters applied)
    without breaking clients.
    """

    posts: list[PostResponse]
    total: int