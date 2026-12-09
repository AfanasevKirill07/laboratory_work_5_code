"""Интеграционный тест book_room на реальной базе.

Сценарий: создаём комнату в реальной БД (в транзакции теста), вызываем book_room
через настоящие репозитории RoomRepository/BookingRepository и проверяем, что
бронирование действительно сохранено в таблице bookings с правильными полями.
Транзакция откатывается фикстурой db_session после теста, поэтому повторный
прогон на той же базе остаётся зелёным.
"""

from datetime import datetime

import pytest

from app.models import Booking, Room
from app.repositories import BookingRepository, RoomRepository
from app.service import book_room


@pytest.mark.integration
def test_book_room_persists_booking_in_real_db(db_session):
    # Arrange: добавляем комнату в реальную БД (откатится после теста).
    room = Room(id=100, name="Тестовая переговорка", capacity=4)
    db_session.add(room)
    db_session.flush()

    rooms = RoomRepository(db_session)
    bookings = BookingRepository(db_session)
    start = datetime(2026, 5, 1, 9, 0)
    end = datetime(2026, 5, 1, 10, 0)

    # Act: бронируем через доменный сервис с настоящими репозиториями.
    result = book_room(
        room_id=room.id,
        organizer="Анна",
        start=start,
        end=end,
        rooms=rooms,
        bookings=bookings,
    )

    # Assert: бронирование действительно лежит в таблице bookings.
    saved = (
        db_session.query(Booking)
        .filter(Booking.id == result.id)
        .one()
    )
    assert saved.room_id == room.id
    assert saved.organizer == "Анна"
    assert saved.start_time == start
    assert saved.end_time == end
