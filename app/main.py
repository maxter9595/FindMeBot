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

    if check_db.check_db():
        print('Database is ready and initialized')
        print(f"Error status: {check_db.error}")

        bot = VKBot(settings, repository)
        bot.run()
    else:
        print(f"Database initialization failed: {check_db.error}")


if __name__ == '__main__':
    main()
