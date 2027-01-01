from typing import Optional

import sqlalchemy as sq
from sqlalchemy_utils import create_database, database_exists

from infra.db.models import Genders, Status, form_tables
from infra.db.session import get_engine, session_scope
from infra.logging import get_logger

logger = get_logger(__name__)


class CheckDb():
    def __init__(self) -> None:
        self.error: Optional[str] = None
        self.tables = ['genders', 'status', 'cities', 'users', 'criteria', 'favorites', 'exceptions']

    def exists_db(self) -> bool:
        """
        Проверяет наличие БД в Postgres

        Выводимый параметр:
        bool : True - есть база данных, False - нет базы данных
        """
        return bool(database_exists(get_engine().url))

    def create_db(self) -> None:
        """
        Создает базу данных
        """
        try:
            engine = get_engine()
            if not self.exists_db():
                logger.info("Creating database...")
                create_database(engine.url)
                logger.info("Database created successfully")
                self.error = None
            else:
                logger.info("Database already exists")
        except Exception as e:
            self.error = str(e)
            logger.error(f"Error creating database: {e}")

    def exists_tables(self, table_name: str) -> bool:
        """
        Проверяет существование таблицы в БД

        Вводной параметр:
        - table_name: наименование таблицы

        Выводимый параметр:
        bool : True -таблица есть в БД,
               False - таблица отсутствует в БД
        """
        return sq.inspect(get_engine()).has_table(table_name)

    def create_tables(self) -> None:
        """
        Создает таблицы в БД
        """
        try:
            engine = get_engine()
            logger.info("Creating tables...")
            form_tables(engine)

            for name_table in self.tables:
                if not self.exists_tables(name_table):
                    self.error = f'Таблица {name_table} не создана'
                    logger.error(f"Error: Table {name_table} not created")
                    break
            else:
                self.error = None
                logger.info("All tables created successfully")

        except Exception as e:
            self.error = str(e)
            logger.error(f"Error creating tables: {e}")

    def fill_tables(self) -> None:
        """
        Заполняет таблицу genders и statuses
        """
        try:
            logger.info("Filling tables...")
            with session_scope() as session:
                genders = session.query(Genders).all()
                statuses = session.query(Status).all()

                if not genders:
                    female = Genders(id=1, gender='Женщина')
                    male = Genders(id=2, gender='Мужчина')
                    session.add_all([female, male])
                    self.error = None
                    logger.info("Genders table filled successfully")

                if not statuses:
                    single = Status(id=1, status='Не женат (не замужем)')
                    couple = Status(id=2, status='В поиске')
                    session.add_all([single, couple])
                    self.error = None
                    logger.info("Statuses table filled successfully")

        except Exception as e:
            self.error = str(e)
            logger.error(f"Error filling tables: {e}")

    def check_db(self) -> bool:
        """
        Проверка, есть база данных или нет
        Если нет - создадим
        """
        try:
            self.create_db()
            self.create_tables()
            self.fill_tables()
            return self.error is None
        except Exception as e:
            self.error = str(e)
            logger.error(f"Error in check_db: {e}")
            return False
