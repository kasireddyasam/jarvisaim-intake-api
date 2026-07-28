"""
Post Service — all database operations on the posts table.

Encapsulates all Supabase calls so routes stay thin. Any change to
how we store posts (schema, ordering, filtering) happens here in one place.

This is the equivalent of a Spring Boot @Service class talking to a repository.
"""

from typing import Optional
from uuid import UUID

from src.models.post import PostCreate, PostUpdate, PostResponse
from src.services.supabase_client import get_admin_client
from src.utils.logger import get_logger


logger = get_logger(__name__)


# The table name — one source of truth
POSTS_TABLE = "posts"


class PostService:
    """Data-access layer for the posts table."""

    def __init__(self):
        """Cache the Supabase admin client at init."""
        self._client = get_admin_client()

    def create(self, payload: PostCreate, created_by: Optional[UUID] = None) -> PostResponse:
        """
        Insert a new post.

        Args:
            payload: The validated PostCreate from the request.
            created_by: The authenticated user ID. Optional for now
                        (will be required once auth is wired in).

        Returns:
            The newly created post as a PostResponse.

        Raises:
            RuntimeError: If Supabase returns an error or empty result.
        """
        row = {
            "text_content": payload.text_content,
            "links": payload.links,
            "image_urls": payload.image_urls,
            "topic": payload.normalized_topic(),
            "date_posted": payload.date_posted.isoformat() if payload.date_posted else None,
            "status": "pending",
        }
        if created_by:
            row["created_by"] = str(created_by)

        logger.info(f"Creating post (topic={row['topic']}, images={len(payload.image_urls)})")

        result = self._client.table(POSTS_TABLE).insert(row).execute()

        if not result.data:
            raise RuntimeError("Supabase returned no data after insert")

        return PostResponse(**result.data[0])

    def list(
        self,
        status: Optional[str] = None,
        topic: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[PostResponse], int]:
        """
        Fetch posts with optional filters.

        Args:
            status: Filter by status (pending / processing / done / failed).
            topic:  Filter by topic.
            limit:  Max rows to return. Capped at 200.
            offset: Rows to skip (for pagination).

        Returns:
            Tuple of (list of posts, total count matching filters).
        """
        limit = min(limit, 200)

        query = (
            self._client.table(POSTS_TABLE)
            .select("*", count="exact")
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
        )
        if status:
            query = query.eq("status", status)
        if topic:
            query = query.eq("topic", topic)

        result = query.execute()
        posts = [PostResponse(**row) for row in result.data]
        total = result.count or 0

        logger.info(f"Listed {len(posts)}/{total} posts (status={status}, topic={topic})")
        return posts, total

    def get(self, post_id: UUID) -> Optional[PostResponse]:
        """
        Fetch a single post by ID.

        Args:
            post_id: UUID of the post.

        Returns:
            The post, or None if not found.
        """
        result = (
            self._client.table(POSTS_TABLE)
            .select("*")
            .eq("id", str(post_id))
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        return PostResponse(**result.data[0])

    def update(self, post_id: UUID, payload: PostUpdate) -> Optional[PostResponse]:
        """
        Partial update. Only non-None fields in `payload` are updated.

        Args:
            post_id: UUID of the post to update.
            payload: Fields to change.

        Returns:
            The updated post, or None if the post didn't exist.
        """
        updates = payload.model_dump(exclude_none=True)
        if not updates:
            return self.get(post_id)

        result = (
            self._client.table(POSTS_TABLE)
            .update(updates)
            .eq("id", str(post_id))
            .execute()
        )
        if not result.data:
            return None

        logger.info(f"Updated post {post_id} (fields={list(updates.keys())})")
        return PostResponse(**result.data[0])

    def delete(self, post_id: UUID) -> bool:
        """
        Delete a post.

        Args:
            post_id: UUID of the post to delete.

        Returns:
            True if a row was deleted, False if not found.
        """
        result = (
            self._client.table(POSTS_TABLE)
            .delete()
            .eq("id", str(post_id))
            .execute()
        )
        deleted = len(result.data) > 0
        if deleted:
            logger.info(f"Deleted post {post_id}")
        return deleted