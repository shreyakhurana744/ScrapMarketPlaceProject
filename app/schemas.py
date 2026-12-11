"""Pydantic schemas for request validation and API responses."""

from datetime import date
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class CurrentRateItem(BaseModel):
    """Rate card row for a single scrap category."""

    category_id: int
    category_name: str
    unit: str
    current_rate: float
    previous_rate: Optional[float] = None
    change_amount: Optional[float] = None
    change_percent: Optional[float] = None
    trend: Literal["up", "down", "flat", "new"]
    week_start_date: date


class CurrentRatesResponse(BaseModel):
    """Response payload for GET /api/rates/current."""

    last_updated: Optional[date] = None
    is_sample_data: bool = True
    rates: List[CurrentRateItem]


class HistoryPoint(BaseModel):
    """Single weekly rate data point for charts."""

    week_start_date: date
    rate_per_kg: float


class CategoryHistoryResponse(BaseModel):
    """Response payload for GET /api/rates/history/{category_id}."""

    category_id: int
    category_name: str
    unit: str
    history: List[HistoryPoint]


class RateEntryInput(BaseModel):
    """Single category rate submitted by the admin."""

    category_id: int
    rate_per_kg: float = Field(..., gt=0, description="Rate in INR per kg (must be positive)")


class AdminRatesPayload(BaseModel):
    """Request payload for POST /api/admin/rates."""

    week_start_date: date
    rates: List[RateEntryInput] = Field(..., min_length=1)


class AdminRatesResponse(BaseModel):
    """Confirmation payload returned after saving weekly rates."""

    message: str
    week_start_date: date
    saved_count: int


class AdminVerifyPayload(BaseModel):
    """Request payload to verify the admin password in the UI."""

    password: str

