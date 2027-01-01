from typing import Optional

from infra.db.models import Cities, Criteria as DbCriteria, Exceptions, Favorites, Users
from core.entities import Card, Criteria, User
from infra.db.session import session_scope


class Repository:

    def add_user(self, user: User) -> None:
        """
        Добавляет или обновляет пользователя в БД

        Вводной параметр:
        - user: экземпляр класса User
        """
        with session_scope() as session:
            user_query = session.query(Users). \
                filter(Users.id == user.get_user_id()). \
                first()

            if user_query:
                user_query.first_name = user.get_first_name()  # type: ignore[assignment]
                user_query.last_name = user.get_last_name()  # type: ignore[assignment]
                user_query.age = user.get_age()  # type: ignore[assignment]
                user_query.gender_id = user.get_gender()  # type: ignore[assignment]
                user_query.city_id = user.get_city()['id']
                user_query.about_me = user.get_about_me()  # type: ignore[assignment]

            else:
                city_query = session.query(Cities). \
                    filter(Cities.name == user.get_city()['name']). \
                    first()

                if not city_query:
                    new_city = Cities(
                        id=user.get_city()['id'],
                        name=user.get_city()['name']
                    )
                    session.add(new_city)

                new_user = Users(
                    id=user.get_user_id(),
                    first_name=user.get_first_name(),
                    last_name=user.get_last_name(),
                    age=user.get_age(),
                    gender_id=user.get_gender(),
                    city_id=user.get_city()['id'],
                    about_me=user.get_about_me()
                )
                session.add(new_user)

                new_criteria = DbCriteria(
                    user_id=user.get_user_id(),
                    gender_id=user.get_gender(),
                    status=1,
                    age_from=user.get_age() - 5,
                    age_to=user.get_age() + 5,
                    city_id=user.get_city()['id'],
                    has_photo=1)
                session.add(new_criteria)

    def add_favorites(self, user: User) -> None:
        """
        Добавляет партнера пользователя в таблицу favorites
        Используем id таблицы для хранения VK ID пользователя
        """
        card = user.get_card()
        photos = card.photos or []

        profile = 'https://vk.com/id' + str(card.id)

        with session_scope() as session:
            existing_favorite = session.query(Favorites).\
                filter_by(id=card.id, user_id=user.get_user_id()).\
                first()

            if not existing_favorite:
                new_favorite = Favorites(
                    id=card.id,
                    user_id=user.get_user_id(),
                    first_name=card.first_name,
                    last_name=card.last_name,
                    age=card.age,
                    gender_id=card.gender,
                    profile=profile,
                    photo1=photos[0] if photos else '',
                    photo2=photos[1] if len(photos) > 1 else '',
                    photo3=photos[2] if len(photos) > 2 else '',
                    city_id=card.city_id
                )
                session.add(new_favorite)

            existing_exception = session.query(Exceptions).\
                filter_by(id=card.id, user_id=user.get_user_id()).\
                first()

        if existing_exception:
            self.delete_exceptions(user_id=user.get_user_id(), vk_id=card.id)

    def add_exceptions(self, user: User) -> None:
        """
        Добавляет партнера пользователя в таблицу exceptions
        Используем id таблицы для хранения VK ID пользователя
        """
        card = user.get_card()
        photos = card.photos or []

        profile = 'https://vk.com/id' + str(card.id)

        with session_scope() as session:
            existing_exception = session.query(Exceptions).\
                filter_by(id=card.id, user_id=user.get_user_id()).\
                first()

            if not existing_exception:
                new_exception = Exceptions(
                    id=card.id,
                    user_id=user.get_user_id(),
                    first_name=card.first_name,
                    last_name=card.last_name,
                    age=card.age,
                    gender_id=card.gender,
                    profile=profile,
                    photo1=photos[0] if photos else '',
                    photo2=photos[1] if len(photos) > 1 else '',
                    photo3=photos[2] if len(photos) > 2 else '',
                    city_id=card.city_id
                )
                session.add(new_exception)

            existing_favorite = session.query(Favorites). \
                filter_by(id=card.id, user_id=user.get_user_id()). \
                first()

        if existing_favorite:
            self.delete_favorites(user_id=user.get_user_id(), vk_id=card.id)

    def delete_favorites(self, user_id: int, vk_id: int) -> None:
        """
        Удаляет партнера пользователя из таблицы favorites по VK ID
        """
        with session_scope() as session:
            existing_favorite = session.query(Favorites). \
                filter_by(id=vk_id, user_id=user_id). \
                first()

            if existing_favorite:
                session.delete(existing_favorite)

    def delete_exceptions(self, user_id: int, vk_id: int) -> None:
        """
        Удаляет партнера пользователя из таблицы exceptions по VK ID
        """
        with session_scope() as session:
            existing_exception = session.query(Exceptions). \
                filter_by(id=vk_id, user_id=user_id). \
                first()

            if existing_exception:
                session.delete(existing_exception)

    def get_favorites(self, user_id: int) -> Optional[list]:
        """
        Выводит список избранных партнеров по ID пользователя

        Вводной параметр:
        - user_id: VK ID пользователя приложения
        """
        with session_scope() as session:
            existing_favorites = session.query(Favorites, Cities).\
                join(Cities, Cities.id == Favorites.city_id).\
                filter(Favorites.user_id == user_id).\
                all()

        card_list = []
        if existing_favorites:
            for item, item2 in existing_favorites:
                card = Card(kind=Card.FAVORITE)
                card.id = item.id
                card.first_name = item.first_name
                card.last_name = item.last_name
                card.age = item.age
                card.gender = item.gender_id
                card.profile = item.profile
                card.photos = [item.photo1, item.photo2, item.photo3]
                card.city_id = item2.id
                card.city_name = item2.name
                card_list.append(card)

        if len(card_list) > 0:
            return card_list
        else:
            return None

    def get_exceptions(self, user_id: int) -> Optional[list]:
        """
        Выводит список партнеров, включенных в черный список, по ID пользователя

        Вводной параметр:
        - user_id: VK ID пользователя приложения
        """
        with session_scope() as session:
            existing_exceptions = session.query(Exceptions, Cities).\
                join(Cities, Cities.id == Exceptions.city_id).\
                filter(Exceptions.user_id == user_id).\
                all()

        card_list = []
        if existing_exceptions:
            for item, item2 in existing_exceptions:
                card = Card(kind=Card.EXCEPTION)
                card.id = item.id
                card.first_name = item.first_name
                card.last_name = item.last_name
                card.age = item.age
                card.gender = item.gender_id
                card.profile = item.profile
                card.photos = [item.photo1, item.photo2, item.photo3]
                card.city_id = item2.id
                card.city_name = item2.name
                card_list.append(card)

        if len(card_list) > 0:
            return card_list
        else:
            return None

    def get_user(self, user_id: int) -> Optional[User]:
        """
        Выводит информацию о пользователе,
        содержащуюся в экземпляре класса User

        Вводимый параметр:
        - user_id: VK ID пользователя приложения
        """
        with session_scope() as session:
            existing_user = session.query(Users, Cities).\
                join(Cities, Cities.id == Users.city_id).\
                filter(Users.id == user_id).\
                all()

        if not existing_user:
            return None

        user = User(user_id)
        for item, item2 in existing_user:
            user.set_first_name(item.first_name)
            user.set_last_name(item.last_name)
            user.set_age(item.age)
            user.set_gender(item.gender_id)
            user.set_about_me(item.about_me)
            user.set_city({'id': item2.id, 'title': item2.name})

            criteria = self.open_criteria(user_id)
            user.set_criteria(criteria)
            return user

        return None

    def open_criteria(self, user_id: int) -> Criteria:
        """
        Выводит критерии пользователя приложения,
        содержащуюся в экземпляре класса Criteria

        Вводимый параметр:
        - user_id: VK ID пользователя приложения
        """
        with session_scope() as session:
            existing_criteria = session.query(DbCriteria, Cities). \
                join(Cities, Cities.id == DbCriteria.city_id). \
                filter(DbCriteria.user_id == user_id). \
                all()

        if not existing_criteria:
            return Criteria()

        criteria = Criteria()
        for item, item2 in existing_criteria:
            criteria.id = item.id
            criteria.gender_id = item.gender_id
            criteria.status = item.status
            criteria.age_from = item.age_from
            criteria.age_to = item.age_to
            criteria.city = {'id': item2.id, 'name': item2.name}
            criteria.has_photo = item.has_photo
            return criteria

        return Criteria()

    def save_criteria(self, user: User) -> None:
        """
        Сохраняет критерии пользователя

        Вводной параметр:
        - экземпляр класса User
        """
        criteria = user.get_criteria()
        assert criteria.city is not None

        with session_scope() as session:
            existing_city = session.query(Cities).\
                filter_by(name=criteria.city['name']).\
                first()

            if not existing_city:
                new_city = Cities(
                    id=criteria.city['id'],
                    name=criteria.city['name']
                )
                session.add(new_city)

            criteria_data = session.query(DbCriteria).\
                filter_by(id=criteria.id, user_id=user.get_user_id()).\
                first()

            if criteria_data:
                criteria_data.gender_id = criteria.gender_id  # type: ignore[assignment]
                criteria_data.status = criteria.status  # type: ignore[assignment]
                criteria_data.age_from = criteria.age_from  # type: ignore[assignment]
                criteria_data.age_to = criteria.age_to  # type: ignore[assignment]
                criteria_data.city_id = criteria.city['id']
                criteria_data.has_photo = criteria.has_photo  # type: ignore[assignment]

            else:
                new_criteria = DbCriteria(
                    user_id=user.get_user_id(),
                    gender_id=criteria.gender_id,
                    status=criteria.status,
                    age_from=criteria.age_from,
                    age_to=criteria.age_to,
                    city_id=criteria.city['id'],
                    has_photo=criteria.has_photo
                )
                session.add(new_criteria)

    def get_users(self) -> dict:
        """
        Получает всех пользователей из БД
        Возвращает словарь {user_id: User}
        """
        users_dict = {}

        with session_scope() as session:
            existing_users = session.query(Users, Cities).\
                join(Cities, Cities.id == Users.city_id).\
                all()

            for user_obj, city_obj in existing_users:
                user = User(user_obj.id)
                user.set_first_name(user_obj.first_name)
                user.set_last_name(user_obj.last_name)
                user.set_age(user_obj.age)
                user.set_gender(user_obj.gender_id)
                user.set_about_me(user_obj.about_me)
                user.set_city({'id': city_obj.id, 'title': city_obj.name})

                criteria = self.open_criteria(user_obj.id)
                user.set_criteria(criteria)

                users_dict[user_obj.id] = user

        return users_dict
