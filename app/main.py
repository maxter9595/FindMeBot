"""Application entry point (composition root)."""
from CheckDb.Classes.CheckDb import CheckDb
from Repository.repository import Repository

from app.bot import VKBot
from app.config import Settings


def main() -> None:
    settings = Settings.from_env()
    check_db = CheckDb()
    repository = Repository()

    print('Bot is running...')

    # The schema is managed by Alembic migrations (see the `migrate` service
    # or run `alembic upgrade head`). Here we only seed idempotent reference data.
    check_db.fill_tables()

    bot = VKBot(settings, repository)
    bot.run()


if __name__ == '__main__':
    main()
