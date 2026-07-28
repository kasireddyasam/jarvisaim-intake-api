"""
Supabase client factory.

Two clients are exposed:

- `get_anon_client()`: uses the publishable (anon) key. Respects RLS.
  Used when acting on behalf of a specific user.

- `get_admin_client()`: uses the secret (service_role) key. Bypasses RLS.
  Used for backend-only tasks like admin operations or storage uploads.

Both are cached — Supabase clients are safe to reuse across requests,
and creating a new one per request is wasteful.
"""

from functools import lru_cache

from supabase import create_client, Client

from src.config.settings import settings
from src.utils.logger import get_logger


logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_anon_client() -> Client:
    """
    Get the Supabase client using the publishable (anon) key.

    This client respects Row Level Security policies. Use it when
    the request context represents a specific authenticated user.

    Returns:
        A cached Supabase Client instance.
    """
    logger.info("Initializing Supabase anon client")
    return create_client(
        settings.SUPABASE_URL,
        settings.SUPABASE_PUBLISHABLE_KEY,
    )


@lru_cache(maxsize=1)
def get_admin_client() -> Client:
    """
    Get the Supabase client using the secret (service_role) key.

    This client bypasses Row Level Security. Use it only for backend-only
    operations that need elevated privileges (e.g. storage uploads,
    admin queries). Never expose responses from this client without
    authorization checks.

    Returns:
        A cached Supabase Client instance.
    """
    logger.info("Initializing Supabase admin client")
    return create_client(
        settings.SUPABASE_URL,
        settings.SUPABASE_SECRET_KEY,
    )