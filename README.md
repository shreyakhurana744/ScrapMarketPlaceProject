# ScrapRate

**ScrapRate** is the first module of a transparent scrap-selling marketplace built for residential societies and offices in India.

> **Note:** The pre-seeded database contains **sample data** (8 categories and 8 weeks of illustrative INR/kg rates) for demonstration purposes.

---

## Problem Statement

Residential housing societies (RWAs) and corporate offices in India generate recurring volumes of recyclable dry waste—newspaper, cardboard, PET plastic, metals, and e-waste—yet often sell it through informal channels with opaque, inconsistent pricing. Without a transparent weekly benchmark, facility managers and society committees cannot easily verify fair payouts or track price trends over time.

**ScrapRate** solves this first step by publishing a clean, transparent weekly rate card per category, historical price trends, and an instant payout estimator.

---

## Features

- **Weekly Rate Card (`/`):** Displays current INR/kg rates across 8 seeded categories (*Newspaper, Cardboard, Mixed Paper, Plastic (PET), Iron, Aluminium, Copper, E-waste*), week-over-week change (`▲`/`▼` and `%`), and a "Last updated" date.
- **8-Week Rate History Chart:** Clicking any category row renders an interactive Chart.js line chart of its weekly rate progression.
- **Scrap Value Calculator:** Select a category and enter estimated weight (kg) to calculate expected payout (`rate × weight`), with a clear disclaimer that final payment is based on weighing at pickup.
- **Password-Protected Admin Portal (`/admin`):** Protected via the `ADMIN_PASSWORD` environment variable (defaults to `admin123` for local development). Allows publishing a new week's rates for all categories or editing the latest week's rates.
- **REST API + SQLite Persistence:** FastAPI backend with SQLAlchemy ORM (`categories` and `rates` tables), automatically seeded on first startup.

---

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy, SQLite
- **Frontend:** Plain HTML5, CSS3, Vanilla JavaScript (no build step), Chart.js (via CDN)

---

## How to Run

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**

   ```powershell
   pip install -r requirements.txt
   ```

3. **(Optional) Set an admin password:**

   ```powershell
   $env:ADMIN_PASSWORD = "your-secret-password"
   ```
   *(If omitted, the development default is `admin123`.)*

4. **Start the server:**

   ```powershell
   uvicorn app.main:app --reload
   ```

5. **Open in your browser:**
   - Public Rate Card: `http://127.0.0.1:8000/`
   - Admin Portal: `http://127.0.0.1:8000/admin`
   - Interactive API Docs (Swagger UI): `http://127.0.0.1:8000/docs`

---

## API Endpoints

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/rates/current` | Public | Latest rate per category, week-over-week change, and last updated date |
| `GET` | `/api/rates/history/{category_id}` | Public | Chronological weekly rate history for a category |
| `POST` | `/api/admin/verify` | Body password | Verifies admin password for the `/admin` UI |
| `POST` | `/api/admin/rates` | `X-Admin-Password` header | Upserts weekly rates for a given `week_start_date` |

---

## Screenshots

*Placeholders — add screenshots after running locally:*

- **Public Rate Card, History Chart & Calculator (`/`)**
  `![Public Rate Card Placeholder](docs/screenshots/public-rate-card.png)`
- **Admin Weekly Rate Editor (`/admin`)**
  `![Admin Portal Placeholder](docs/screenshots/admin-portal.png)`

---

## Roadmap

1. **Pickup Scheduling:** Allow society managers/offices to book recurring or one-off pickup slots with estimated volumes.
2. **Weigh-and-Receipt Flow:** Digital weighing confirmation at pickup, instant itemized e-receipt generation, and UPI/bank payout tracking.
3. **Ratings & Vendor Trust:** Society ratings for pickup punctuality, cleanliness, and weighing accuracy.
4. **Impact Dashboard:** Monthly CO₂ saved, landfill diversion (kg), and water/energy conserved per society or office.
5. **ML Waste Classifier:** Photo-based waste category identification and contamination check before pickup booking.

