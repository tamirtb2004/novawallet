"""
Unit and Integration Tests for novawallet
Tests all PRD functional requirements and calculations.
"""

import os
import shutil
import tempfile
import pytest
from budget_tracker import BudgetTracker, Expense, STANDARD_CATEGORIES
from app import app


@pytest.fixture
def temp_tracker():
    """Provides a fresh BudgetTracker instance with a temporary directory."""
    temp_dir = tempfile.mkdtemp()
    tracker = BudgetTracker(data_dir=temp_dir)
    tracker.set_monthly_budget(1000.0)
    tracker.clear_all()
    yield tracker
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def client(temp_tracker):
    """Provides a Flask test client using the temporary tracker."""
    import app as flask_module
    flask_module.tracker = temp_tracker
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestExpenseModel:
    def test_valid_expense_creation(self):
        exp = Expense(amount=50.0, category="Food", date_str="2026-08-01", note="Dinner")
        assert exp.amount == 50.0
        assert exp.category == "Food"
        assert exp.date == "2026-08-01"
        assert exp.note == "Dinner"
        assert exp.id is not None

    def test_invalid_amount_raises_error(self):
        with pytest.raises(ValueError, match="greater than 0"):
            Expense(amount=0)

        with pytest.raises(ValueError, match="greater than 0"):
            Expense(amount=-15.5)

    def test_invalid_category_defaults_to_other(self):
        exp = Expense(amount=30.0, category="CryptoGambling")
        assert exp.category == "Other"

    def test_empty_category_defaults_to_other(self):
        exp = Expense(amount=20.0, category="")
        assert exp.category == "Other"

    def test_date_defaults_to_today(self):
        from datetime import date
        exp = Expense(amount=10.0, category="Transport")
        assert exp.date == date.today().isoformat()


class TestBudgetCalculations:
    def test_total_spent_calculation(self, temp_tracker):
        assert temp_tracker.TotalSpent() == 0.0
        temp_tracker.add_expense(amount=100.0, category="Food")
        temp_tracker.add_expense(amount=50.50, category="Transport")
        assert temp_tracker.TotalSpent() == 150.50

    def test_remaining_balance(self, temp_tracker):
        temp_tracker.set_monthly_budget(1000.0)
        temp_tracker.add_expense(amount=250.0, category="Bills")
        assert temp_tracker.get_remaining_balance() == 750.0

    def test_status_ok_under_80_percent(self, temp_tracker):
        temp_tracker.set_monthly_budget(1000.0)
        temp_tracker.add_expense(amount=790.0, category="Bills") # 79%
        status_label, status_code = temp_tracker.get_budget_status()
        assert status_code == "ok"
        assert temp_tracker.get_alerts() is None

    def test_warning_banner_at_80_percent(self, temp_tracker):
        temp_tracker.set_monthly_budget(1000.0)
        temp_tracker.add_expense(amount=800.0, category="Bills") # exactly 80%
        status_label, status_code = temp_tracker.get_budget_status()
        assert status_code == "near_limit"
        
        alert = temp_tracker.get_alerts()
        assert alert is not None
        assert alert["level"] == "warning"
        assert alert["message"] == "Heads-up: You reached 80% of your budget."

    def test_warning_banner_between_80_and_100_percent(self, temp_tracker):
        temp_tracker.set_monthly_budget(1000.0)
        temp_tracker.add_expense(amount=950.0, category="Food") # 95%
        status_label, status_code = temp_tracker.get_budget_status()
        assert status_code == "near_limit"
        
        alert = temp_tracker.get_alerts()
        assert alert is not None
        assert alert["message"] == "Heads-up: You reached 80% of your budget."

    def test_alert_banner_when_exceeding_budget(self, temp_tracker):
        temp_tracker.set_monthly_budget(1000.0)
        temp_tracker.add_expense(amount=1001.0, category="Bills") # 100.1%
        status_label, status_code = temp_tracker.get_budget_status()
        assert status_code == "over_budget"
        
        alert = temp_tracker.get_alerts()
        assert alert is not None
        assert alert["level"] == "danger"
        assert alert["message"] == "Warning: You exceeded your budget!"
        assert temp_tracker.get_remaining_balance() < 0

    def test_category_breakdown(self, temp_tracker):
        temp_tracker.add_expense(amount=100.0, category="Food")
        temp_tracker.add_expense(amount=100.0, category="Transport")
        breakdown = temp_tracker.get_category_breakdown()
        assert breakdown["Food"]["amount"] == 100.0
        assert breakdown["Food"]["percentage"] == 50.0
        assert breakdown["Transport"]["amount"] == 100.0
        assert breakdown["Transport"]["percentage"] == 50.0
        assert breakdown["Bills"]["amount"] == 0.0


class TestCsvPersistence:
    def test_save_and_load_csv(self, temp_tracker):
        temp_tracker.add_expense(amount=45.0, category="Food", date_str="2026-08-10", note="Lunch")
        temp_tracker.add_expense(amount=120.0, category="Bills", date_str="2026-08-12", note="Electric")
        
        # Create a second tracker pointing to same dir
        second_tracker = BudgetTracker(data_dir=temp_tracker.data_dir)
        assert len(second_tracker.expenses) == 2
        assert second_tracker.TotalSpent() == 165.0


class TestFlaskAPI:
    def test_get_summary_endpoint(self, client):
        res = client.get("/api/summary")
        assert res.status_code == 200
        data = res.get_json()
        assert "monthly_budget" in data
        assert "total_spent" in data
        assert "remaining_balance" in data

    def test_add_expense_endpoint(self, client):
        res = client.post("/api/expenses", json={
            "amount": 75.50,
            "category": "Entertainment",
            "date": "2026-08-15",
            "note": "Concert ticket"
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data["success"] is True
        assert data["expense"]["amount"] == 75.50

    def test_add_invalid_amount_fails(self, client):
        res = client.post("/api/expenses", json={
            "amount": -20,
            "category": "Food"
        })
        assert res.status_code == 400
        data = res.get_json()
        assert data["success"] is False

    def test_update_budget_endpoint(self, client):
        res = client.post("/api/budget", json={"amount": 3500.0})
        assert res.status_code == 200
        data = res.get_json()
        assert data["summary"]["monthly_budget"] == 3500.0

    def test_export_csv_endpoint(self, client):
        client.post("/api/expenses", json={"amount": 50.0, "category": "Food"})
        res = client.get("/api/export-csv")
        assert res.status_code == 200
        assert "text/csv" in res.content_type