"""Seed script that populates 8 scrap categories and 8 weeks of sample rates."""

from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.models import Category, Rate

# 8 core scrap categories commonly collected from Indian residential societies & offices.
# Each tuple holds: (category_name, 8_weekly_sample_rates_oldest_to_newest_in_INR_per_kg)
SAMPLE_CATEGORIES_AND_RATES = [
    ("Newspaper", [14.0, 14.5, 14.5, 15.0, 14.5, 15.5, 15.0, 16.0]),
    ("Cardboard", [10.5, 10.5, 11.0, 11.5, 11.0, 11.5, 12.0, 11.5]),
    ("Mixed Paper", [8.0, 8.5, 8.0, 8.5, 9.0, 8.5, 9.0, 9.5]),
    ("Plastic (PET)", [24.0, 25.0, 24.5, 26.0, 25.5, 27.0, 26.5, 28.0]),
    ("Iron", [30.0, 31.0, 30.5, 32.0, 33.0, 32.5, 31.5, 32.0]),
    ("Aluminium", [118.0, 120.0, 119.0, 122.0, 125.0, 124.0, 128.0, 126.0]),
    ("Copper", [690.0, 695.0, 705.0, 700.0, 712.0, 720.0, 715.0, 725.0]),
    ("E-waste", [42.0, 44.0, 43.0, 45.0, 48.0, 47.0, 50.0, 52.0]),
]


def get_current_week_monday(reference_date: date | None = None) -> date:
    """Return the Monday date for the week containing reference_date."""
    today = reference_date or date.today()
    return today - timedelta(days=today.weekday())


def seed_database(db: Session) -> None:
    """
    Populate categories and 8 weeks of sample rates if the database is empty.
    Safe to run on every app startup (idempotent).
    """
    existing_count = db.query(Category).count()
    if existing_count > 0:
        return

    current_monday = get_current_week_monday()
    # Build 8 Monday dates from oldest (7 weeks ago) to newest (current week).
    week_dates = [current_monday - timedelta(weeks=offset) for offset in range(7, -1, -1)]

    for name, weekly_rates in SAMPLE_CATEGORIES_AND_RATES:
        category = Category(name=name, unit="kg")
        db.add(category)
        db.flush()  # Assign category.id before inserting child Rate rows.

        for week_date, rate_value in zip(week_dates, weekly_rates):
            db.add(
                Rate(
                    category_id=category.id,
                    rate_per_kg=rate_value,
                    week_start_date=week_date,
                )
            )

    db.commit()

