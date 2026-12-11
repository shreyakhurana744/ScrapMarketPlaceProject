"""Verification tests for ScrapRate API endpoints and page routes."""

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.seed import seed_database


class ScrapRateApiTests(unittest.TestCase):
    """End-to-end tests using an isolated temporary SQLite database."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test_scraprate.db"
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

        db = TestingSessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_html_pages_serve_successfully(self):
        public_res = self.client.get("/")
        self.assertEqual(public_res.status_code, 200)
        self.assertIn("ScrapRate", public_res.text)
        self.assertIn("Sample Data", public_res.text)

        admin_res = self.client.get("/admin")
        self.assertEqual(admin_res.status_code, 200)
        self.assertIn("ScrapRate Admin", admin_res.text)

    def test_get_current_rates_returns_8_seeded_categories(self):
        res = self.client.get("/api/rates/current")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["is_sample_data"])
        self.assertIsNotNone(data["last_updated"])
        self.assertEqual(len(data["rates"]), 8)

        names = [item["category_name"] for item in data["rates"]]
        expected = [
            "Newspaper",
            "Cardboard",
            "Mixed Paper",
            "Plastic (PET)",
            "Iron",
            "Aluminium",
            "Copper",
            "E-waste",
        ]
        self.assertEqual(names, expected)

    def test_get_category_history_returns_8_weeks(self):
        res = self.client.get("/api/rates/history/1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["category_name"], "Newspaper")
        self.assertEqual(len(data["history"]), 8)

        missing = self.client.get("/api/rates/history/999")
        self.assertEqual(missing.status_code, 404)

    def test_admin_verify_and_protected_rates_upsert(self):
        # Verify fails with wrong password
        bad_verify = self.client.post("/api/admin/verify", json={"password": "wrong"})
        self.assertEqual(bad_verify.status_code, 401)

        # Verify succeeds with default dev password
        good_verify = self.client.post("/api/admin/verify", json={"password": "admin123"})
        self.assertEqual(good_verify.status_code, 200)
        self.assertTrue(good_verify.json()["authenticated"])

        # POST /api/admin/rates requires valid X-Admin-Password header
        unauth = self.client.post(
            "/api/admin/rates",
            json={
                "week_start_date": "2026-12-14",
                "rates": [{"category_id": 1, "rate_per_kg": 18.0}],
            },
        )
        self.assertEqual(unauth.status_code, 401)

        # Authorized POST adds a new week's rate
        auth_post = self.client.post(
            "/api/admin/rates",
            headers={"X-Admin-Password": os.getenv("ADMIN_PASSWORD", "admin123")},
            json={
                "week_start_date": "2026-12-14",
                "rates": [{"category_id": 1, "rate_per_kg": 18.0}],
            },
        )
        self.assertEqual(auth_post.status_code, 200)
        self.assertEqual(auth_post.json()["saved_count"], 1)

        # Confirm current rate and 9-week history reflect the new rate
        history_res = self.client.get("/api/rates/history/1").json()
        self.assertEqual(len(history_res["history"]), 9)
        self.assertEqual(history_res["history"][-1]["rate_per_kg"], 18.0)

        # Edit same week's rate (upsert)
        edit_post = self.client.post(
            "/api/admin/rates",
            headers={"X-Admin-Password": os.getenv("ADMIN_PASSWORD", "admin123")},
            json={
                "week_start_date": "2026-12-14",
                "rates": [{"category_id": 1, "rate_per_kg": 17.5}],
            },
        )
        self.assertEqual(edit_post.status_code, 200)
        history_after_edit = self.client.get("/api/rates/history/1").json()
        self.assertEqual(len(history_after_edit["history"]), 9)
        self.assertEqual(history_after_edit["history"][-1]["rate_per_kg"], 17.5)


if __name__ == "__main__":
    unittest.main()

