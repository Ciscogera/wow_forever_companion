import os
import reflex as rx
from reflex.plugins.sitemap import SitemapPlugin

raw_db_url = os.getenv("DATABASE_URL", "sqlite:///wow_forever.db").strip()
if raw_db_url.startswith("postgres://"):
    raw_db_url = raw_db_url.replace("postgres://", "postgresql+psycopg://", 1)
elif raw_db_url.startswith("postgresql://"):
    raw_db_url = raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)

config = rx.Config(
    app_name="wow_forever_app",
    db_url=raw_db_url,
    disable_plugins=[SitemapPlugin],
)