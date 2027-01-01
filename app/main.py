"""Application entry point (composition root)."""
import logging

from infra.db.check_db import CheckDb
from infra.db.repository import Repository

from app.bot import VKBot
from app.config import Settings

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_env()
    check_db = CheckDb()
    repository = Repository()

    logger.info('Bot is running...')

    # The schema is managed by Alembic migrations (see the `migrate` service
    # or run `alembic upgrade head`). Here we only seed idempotent reference data.
    check_db.fill_tables()

    bot = VKBot(settings, repository)
    bot.run()


if __name__ == '__main__':
    main()
