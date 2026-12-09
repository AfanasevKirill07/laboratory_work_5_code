"""Доменные тесты book_room.

Покрытие границ пересечения (один параметризованный тест):
- из списка TODO: касание слева/справа (09:00-10:00, 11:00-12:00) — не пересекаются;
  частичное пересечение справа/слева (10:30-11:30, 09:30-10:30), полное совпадение
  (10:00-11:00), покрытие снаружи (09:00-12:00), вложение внутрь (10:15-10:45) — отклоняются.
- дополнительно добавлены группой: начало совпадает с началом существующего, а конец внутри
  (10:00-10:30), и начало внутри, а конец совпадает с концом существующего (10:30-11:00) —
  оба являются пересечением, потому что интервалы полуоткрытые только на стыке [start, end)
  по смыслу проверки (start < other_end and other_start < end), а здесь общая часть ненулевая.
"""

from datetime import datetime

import pytest

from app.models import Booking
from app.service import book_room

pytestmark = pytest.mark.unit


def test_book_room_success_adds_booking(fake_rooms, fake_bookings):
    """Свободный интервал: бронирование создаётся и попадает в хранилище."""
    start = datetime(2026, 1, 1, 12, 0)
    end = datetime(2026, 1, 1, 13, 0)

    booking = book_room(
        room_id=1,
        organizer="Анна",
        start=start,
        end=end,
        rooms=fake_rooms,
        bookings=fake_bookings,
    )

    assert booking in fake_bookings.added
    assert len(fake_bookings.added) == 1
    assert booking.room_id == 1
    assert booking.organizer == "Анна"
    assert booking.start_time == start
    assert booking.end_time == end


def test_book_room_missing_room_raises_lookup_error(fake_rooms, fake_bookings):
    """Несуществующая комната: LookupError, список бронирований не меняется."""
    before = list(fake_bookings.added)

    with pytest.raises(LookupError):
        book_room(
            room_id=999,
            organizer="Анна",
            start=datetime(2026, 1, 1, 12, 0),
            end=datetime(2026, 1, 1, 13, 0),
            rooms=fake_rooms,
            bookings=fake_bookings,
        )

    assert fake_bookings.added == before


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (datetime(2026, 1, 1, 13, 0), datetime(2026, 1, 1, 12, 0)),  # начало позже конца
        (datetime(2026, 1, 1, 12, 0), datetime(2026, 1, 1, 12, 0)),  # начало == конец
    ],
)
def test_book_room_invalid_interval_raises_value_error(
    fake_rooms, fake_bookings, start, end
):
    """Начало не раньше конца (start >= end): ValueError, список не меняется."""
    before = list(fake_bookings.added)

    with pytest.raises(ValueError):
        book_room(
            room_id=1,
            organizer="Анна",
            start=start,
            end=end,
            rooms=fake_rooms,
            bookings=fake_bookings,
        )

    assert fake_bookings.added == before


@pytest.mark.parametrize(
    ("start", "end", "should_succeed"),
    [
        # Границы без пересечения (стык в стык): допустимы.
        (datetime(2026, 1, 1, 9, 0), datetime(2026, 1, 1, 10, 0), True),
        (datetime(2026, 1, 1, 11, 0), datetime(2026, 1, 1, 12, 0), True),
        # Пересечения: должны отклоняться.
        (datetime(2026, 1, 1, 10, 30), datetime(2026, 1, 1, 11, 30), False),
        (datetime(2026, 1, 1, 9, 30), datetime(2026, 1, 1, 10, 30), False),
        (datetime(2026, 1, 1, 10, 0), datetime(2026, 1, 1, 11, 0), False),
        (datetime(2026, 1, 1, 9, 0), datetime(2026, 1, 1, 12, 0), False),
        (datetime(2026, 1, 1, 10, 15), datetime(2026, 1, 1, 10, 45), False),
        # Дополнительные границы (добавлены группой).
        (datetime(2026, 1, 1, 10, 0), datetime(2026, 1, 1, 10, 30), False),
        (datetime(2026, 1, 1, 10, 30), datetime(2026, 1, 1, 11, 0), False),
    ],
    ids=[
        "touches-left-no-overlap",
        "touches-right-no-overlap",
        "overlaps-right-partial",
        "overlaps-left-partial",
        "exact-match",
        "covers-existing",
        "inside-existing",
        "same-start-ends-inside",
        "starts-inside-same-end",
    ],
)
def test_book_room_overlap_boundaries(
    fake_rooms, fake_bookings, start, end, should_succeed
):
    """Границы пересечения вокруг существующего бронирования 10:00-11:00."""
    existing = Booking(
        room_id=1,
        organizer="Уже занято",
        start_time=datetime(2026, 1, 1, 10, 0),
        end_time=datetime(2026, 1, 1, 11, 0),
    )
    fake_bookings.added.append(existing)
    before = list(fake_bookings.added)

    if should_succeed:
        booking = book_room(
            room_id=1,
            organizer="Анна",
            start=start,
            end=end,
            rooms=fake_rooms,
            bookings=fake_bookings,
        )
        assert booking in fake_bookings.added
        assert len(fake_bookings.added) == 2
    else:
        with pytest.raises(ValueError):
            book_room(
                room_id=1,
                organizer="Анна",
                start=start,
                end=end,
                rooms=fake_rooms,
                bookings=fake_bookings,
            )
        # Негативный случай: список бронирований комнаты остался прежним.
        assert fake_bookings.added == before
        assert len(fake_bookings.added) == 1
