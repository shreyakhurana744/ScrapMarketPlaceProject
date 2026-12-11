"""FastAPI entrypoint for ScrapRate: serves pages and REST API endpoints."""

from contextlib import asynccontextmanager
import hmac
import os
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine, get_db
from app.models import Category, Rate
from app.schemas import (
    AdminRatesPayload,
    AdminRatesResponse,
    AdminVerifyPayload,
    CategoryHistoryResponse,
    CurrentRateItem,
    CurrentRatesResponse,
    HistoryPoint,
)
from app.seed import seed_database

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


def get_admin_password() -> str:
    """Read admin password from environment variable (defaults to 'admin123' for dev)."""
    return os.getenv("ADMIN_PASSWORD", "admin123")


def verify_admin_header(x_admin_password: Optional[str] = Header(default=None)) -> None:
    """Dependency that protects admin endpoints using the X-Admin-Password header."""
    expected_password = get_admin_password()
    if not x_admin_password or not hmac.compare_digest(x_admin_password, expected_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing admin password.",
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create database tables and seed initial sample data on startup."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ScrapRate API",
    description="Transparent weekly scrap rates for Indian societies and offices.",
    version="1.0.0",
    lifespan=lifespan,
)

# Serve plain CSS and JS assets from /static.
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ---------------------------------------------------------------------------
# HTML Page Routes (no build step; plain HTML served directly)
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
def read_public_page():
    """Serve the public rate card, chart, and calculator page."""
    return FileResponse(TEMPLATES_DIR / "index.html")


@app.get("/admin", include_in_schema=False)
def read_admin_page():
    """Serve the password-protected admin rate management page."""
    return FileResponse(TEMPLATES_DIR / "admin.html")


# ---------------------------------------------------------------------------
# Public REST API Endpoints
# ---------------------------------------------------------------------------


@app.get("/api/rates/current", response_model=CurrentRatesResponse)
def get_current_rates(db: Session = Depends(get_db)):
    """
    Return the latest rate for every scrap category along with
    its week-over-week change (amount, percentage, and trend direction).
    """
    categories = db.query(Category).order_by(Category.id.asc()).all()
    items: list[CurrentRateItem] = []
    latest_overall_date = None

    for category in categories:
        # Fetch the two most recent weekly entries for this category.
        recent_rates = (
            db.query(Rate)
            .filter(Rate.category_id == category.id)
            .order_by(desc(Rate.week_start_date))
            .limit(2)
            .all()
        )

        if not recent_rates:
            continue

        latest = recent_rates[0]
        previous = recent_rates[1] if len(recent_rates) > 1 else None

        if latest_overall_date is None or latest.week_start_date > latest_overall_date:
            latest_overall_date = latest.week_start_date

        if previous is None:
            change_amount = None
            change_percent = None
            trend = "new"
        else:
            change_amount = round(latest.rate_per_kg - previous.rate_per_kg, 2)
            if previous.rate_per_kg > 0:
                change_percent = round((change_amount / previous.rate_per_kg) * 100, 1)
            else:
                change_percent = 0.0

            if change_amount > 0:
                trend = "up"
            elif change_amount < 0:
                trend = "down"
            else:
                trend = "flat"

        items.append(
            CurrentRateItem(
                category_id=category.id,
                category_name=category.name,
                unit=category.unit,
                current_rate=latest.rate_per_kg,
                previous_rate=previous.rate_per_kg if previous else None,
                change_amount=change_amount,
                change_percent=change_percent,
                trend=trend,
                week_start_date=latest.week_start_date,
            )
        )

    return CurrentRatesResponse(
        last_updated=latest_overall_date,
        is_sample_data=True,
        rates=items,
    )


@app.get("/api/rates/history/{category_id}", response_model=CategoryHistoryResponse)
def get_category_history(category_id: int, db: Session = Depends(get_db)):
    """Return chronological weekly rate history for a single category."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found.",
        )

    rates = (
        db.query(Rate)
        .filter(Rate.category_id == category_id)
        .order_by(Rate.week_start_date.asc())
        .all()
    )

    return CategoryHistoryResponse(
        category_id=category.id,
        category_name=category.name,
        unit=category.unit,
        history=[
            HistoryPoint(
                week_start_date=rate.week_start_date,
                rate_per_kg=rate.rate_per_kg,
            )
            for rate in rates
        ],
    )


# ---------------------------------------------------------------------------
# Admin REST API Endpoints
# ---------------------------------------------------------------------------


@app.post("/api/admin/verify")
def verify_admin_login(payload: AdminVerifyPayload):
    """Verify the admin password so the /admin page can unlock its dashboard."""
    if not hmac.compare_digest(payload.password, get_admin_password()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect admin password.",
        )
    return {"authenticated": True}


@app.post(
    "/api/admin/rates",
    response_model=AdminRatesResponse,
    dependencies=[Depends(verify_admin_header)],
)
def upsert_weekly_rates(payload: AdminRatesPayload, db: Session = Depends(get_db)):
    """
    Create or update weekly rates for the given week_start_date.
    Supports both adding a new week's rates and editing the latest week's rates.
    """
    category_ids = {entry.category_id for entry in payload.rates}
    existing_categories = (
        db.query(Category.id).filter(Category.id.in_(category_ids)).all()
    )
    valid_ids = {row[0] for row in existing_categories}

    invalid_ids = category_ids - valid_ids
    if invalid_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown category_id(s): {sorted(invalid_ids)}",
        )

    saved_count = 0
    for entry in payload.rates:
        existing_rate = (
            db.query(Rate)
            .filter(
                Rate.category_id == entry.category_id,
                Rate.week_start_date == payload.week_start_date,
            )
            .first()
        )
        if existing_rate:
            existing_rate.rate_per_kg = round(entry.rate_per_kg, 2)
        else:
            db.add(
                Rate(
                    category_id=entry.category_id,
                    rate_per_kg=round(entry.rate_per_kg, 2),
                    week_start_date=payload.week_start_date,
                )
            )
        saved_count += 1

    db.commit()

    return AdminRatesResponse(
        message=f"Saved {saved_count} rate(s) for week starting {payload.week_start_date}.",
        week_start_date=payload.week_start_date,
        saved_count=saved_count,
    )

