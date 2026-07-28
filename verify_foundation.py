"""
Sanity check: does the foundation load correctly?
- Settings validate (env vars present)
- Logger works
- Supabase clients initialize and can connect
"""

from src.config.settings import settings
from src.utils.logger import get_logger
from src.services.supabase_client import get_anon_client, get_admin_client


logger = get_logger(__name__)


def main() -> None:
    """Run all foundation checks."""
    logger.info("Foundation check starting...")

    # 1. Config validation
    settings.validate()
    logger.info(f"Supabase URL:      {settings.SUPABASE_URL}")
    logger.info(f"Storage bucket:    {settings.SUPABASE_STORAGE_BUCKET}")
    logger.info(f"CORS origins:      {settings.CORS_ORIGINS}")

    # 2. Anon client — try to reach Supabase
    anon = get_anon_client()
    logger.info(f"Anon client OK:    {anon.rest_url}")

    # 3. Admin client — try a real query against the posts table
    admin = get_admin_client()
    result = admin.table("posts").select("id").limit(1).execute()
    logger.info(f"Admin query OK:    got {len(result.data)} row(s) from posts table")

    logger.info("✅ Foundation is solid.")


if __name__ == "__main__":
    main()