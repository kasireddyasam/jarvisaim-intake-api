"""
Posts endpoints.

Thin HTTP layer that delegates all business logic to PostService.
Auth will be wired in as a dependency once we build the auth middleware.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from src.models.post import (
    PostCreate,
    PostUpdate,
    PostResponse,
    PostListResponse,
)
from src.services.post_service import PostService


router = APIRouter(prefix="/posts", tags=["posts"])


# Single service instance — safe to reuse across requests
_service = PostService()


@router.post(
    "",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new post",
)
def create_post(payload: PostCreate) -> PostResponse:
    """
    Create a new post from the intake form.

    Args:
        payload: Post content (text, links, image URLs, topic).

    Returns:
        The newly created post with server-assigned fields (id, timestamps).
    """
    try:
        return _service.create(payload)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create post: {e}",
        )


@router.get(
    "",
    response_model=PostListResponse,
    summary="List posts with optional filters",
)
def list_posts(
    status_filter: Optional[str] = Query(None, alias="status"),
    topic: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> PostListResponse:
    """
    List posts, newest first, with optional filters.

    Query parameters:
        status: Filter by pipeline status.
        topic:  Filter by topic.
        limit:  Page size (1–200, default 50).
        offset: Number of rows to skip.
    """
    posts, total = _service.list(
        status=status_filter,
        topic=topic,
        limit=limit,
        offset=offset,
    )
    return PostListResponse(posts=posts, total=total)


@router.get(
    "/{post_id}",
    response_model=PostResponse,
    summary="Get a single post by ID",
)
def get_post(post_id: UUID) -> PostResponse:
    """Fetch one post."""
    post = _service.get(post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post {post_id} not found",
        )
    return post


@router.patch(
    "/{post_id}",
    response_model=PostResponse,
    summary="Update a post (partial)",
)
def update_post(post_id: UUID, payload: PostUpdate) -> PostResponse:
    """Update selected fields of a post."""
    updated = _service.update(post_id, payload)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post {post_id} not found",
        )
    return updated


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a post",
)
def delete_post(post_id: UUID) -> None:
    """Delete a post permanently."""
    if not _service.delete(post_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post {post_id} not found",
        )