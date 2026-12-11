"""SQLAlchemy ORM models for ScrapRate."""

from sqlalchemy import Column, Date, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class Category(Base):
    """Represents a recyclable scrap category (e.g., Newspaper, Copper)."""

    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    unit = Column(String(20), nullable=False, default="kg")

    # One-to-many relationship with weekly rate entries.
    rates = relationship("Rate", back_populates="category", cascade="all, delete-orphan")


class Rate(Base):
    """Represents a weekly published rate (INR per kg) for a category."""

    __tablename__ = "rates"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True)
    rate_per_kg = Column(Float, nullable=False)
    week_start_date = Column(Date, nullable=False, index=True)

    # Prevent duplicate rate records for the same category in the same week.
    __table_args__ = (
        UniqueConstraint("category_id", "week_start_date", name="uq_category_week"),
    )

    category = relationship("Category", back_populates="rates")

