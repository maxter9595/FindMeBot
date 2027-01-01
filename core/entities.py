"""Core domain entities: User, Criteria, and Card (no I/O)."""
from __future__ import annotations

from typing import Optional


class Criteria:
    """Search criteria used to match partners."""

    def __init__(self) -> None:
        self.id: int = -1
        self.gender_id: int = 0
        self.status: int = 1
        self.age_from: int = 0
        self.age_to: int = 0
        self.city: Optional[dict] = None
        self.has_photo: int = 1


class User:
    """A bot user and their in-memory dialog/navigation state."""

    def __init__(self, user_id: int) -> None:
        self.__id: int = user_id
        self.__first_name: str = ""
        self.__last_name: str = ""
        self.__age: int = 0
        self.__gender: int = 0
        self.__city: Optional[dict] = None
        self.__about_me: str = ""
        self.__id_msg_edit_id: int = -1
        self.__step: Optional[str] = None
        self.__index_view: int = -1
        self.__list_cards: Optional[list[Card]] = None
        self.__criteria: Optional[Criteria] = None

    def get_user_id(self) -> int:
        return self.__id

    def set_first_name(self, arg: str) -> None:
        self.__first_name = arg

    def get_first_name(self) -> str:
        return self.__first_name

    def set_last_name(self, arg: str) -> None:
        self.__last_name = arg

    def get_last_name(self) -> str:
        return self.__last_name

    def set_age(self, arg: int) -> None:
        self.__age = arg

    def get_age(self) -> int:
        return self.__age

    def set_gender(self, arg: int) -> None:
        self.__gender = arg

    def get_gender(self) -> int:
        return self.__gender

    def get_gender_str(self) -> str:
        return 'Женщина' if self.__gender == 1 else 'Мужчина'

    def set_city(self, arg: Optional[dict]) -> None:
        self.__city = arg

    def get_city(self) -> dict:
        return self.__city  # type: ignore[return-value]

    def set_about_me(self, arg: str) -> None:
        self.__about_me = arg

    def get_about_me(self) -> str:
        return self.__about_me

    def set_id_msg_edit_id(self, arg: int) -> None:
        self.__id_msg_edit_id = arg

    def get_id_msg_edit_id(self) -> int:
        return self.__id_msg_edit_id

    def set_step(self, arg: Optional[str]) -> None:
        self.__step = arg

    def get_step(self) -> Optional[str]:
        return self.__step

    def set_index_view(self, arg: int) -> None:
        self.__index_view = arg

    def get_index_view(self) -> int:
        return self.__index_view

    def set_list_cards(self, arg: Optional[list[Card]]) -> None:
        self.__list_cards = arg

    def get_list_cards(self) -> list[Card]:
        return self.__list_cards  # type: ignore[return-value]

    def get_card(self) -> Card:
        return self.get_list_cards()[self.__index_view]

    def set_criteria(self, arg: Criteria) -> None:
        self.__criteria = arg

    def get_criteria(self) -> Criteria:
        return self.__criteria  # type: ignore[return-value]

    def delete_card(self) -> None:
        self.get_list_cards().pop(self.__index_view)
        self.__index_view = self.__index_view - 1

    def get_size_list_cards(self) -> int:
        return len(self.get_list_cards())

    def to_dict(self) -> dict:
        return {
            'id': self.__id,
            'first_name': self.__first_name,
            'last_name': self.__last_name,
            'age': self.__age,
            'gender': self.__gender,
            'city': self.__city['id'],  # type: ignore[index]
            'about_me': self.__about_me,
        }


class Card:
    """A single partner card shown to the user.

    Replaces the three near-identical classes (CardFind, CardFavorites,
    CardExceptions). `kind` distinguishes how the card is presented and
    mutated: search results can be added to favorites/exceptions, while
    favorites/exceptions cards can only be removed.
    """

    FIND = 'find'
    FAVORITE = 'favorite'
    EXCEPTION = 'exception'

    def __init__(
        self,
        *,
        id: int = 0,
        first_name: str = "",
        last_name: str = "",
        age: int = 0,
        gender: int = 0,
        profile: str = "",
        photos: Optional[list] = None,
        city_id: Optional[int] = None,
        city_name: str = "",
        kind: str = FIND,
    ) -> None:
        self.id = id
        self.first_name = first_name
        self.last_name = last_name
        self.age = age
        self.gender = gender
        self.profile = profile
        self.photos = photos
        self.city_id = city_id
        self.city_name = city_name
        self.kind = kind

    @classmethod
    def from_search(cls, item: dict) -> Card:
        """Build a search-result card from a VK users.search item."""
        return cls(
            id=item['id'],
            first_name=item['first_name'],
            last_name=item['last_name'],
            age=0,
            gender=item['sex'],
            profile='https://vk.com/id' + str(item['id']),
            photos=None,
            city_id=item['city']['id'],
            city_name=item['city']['title'],
            kind=cls.FIND,
        )
