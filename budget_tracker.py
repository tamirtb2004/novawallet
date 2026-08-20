"""
novawallet - Core Budget & Expense Tracker Logic
Adheres to the Smart Budget & Expense Tracker PRD specifications.
"""

import csv
import json
import os
import uuid
from datetime import date
from typing import List, Dict, Any, Optional, Tuple


STANDARD_CATEGORIES = ["Food", "Transport", "Entertainment", "Bills", "Other"]


class Expense:
    def __init__(self, amount: float, category: str = "Other", date_str: Optional[str] = None, note: str = "", expense_id: Optional[str] = None):
        if amount <= 0:
            raise ValueError("Expense amount must be greater than 0.")
        
        self.id = expense_id or str(uuid.uuid4())[:8]
        self.amount = float(amount)
        
        # Category validation: if invalid, default to 'Other' per PRD
        normalized_cat = category.strip().capitalize() if category else "Other"
        matched = next((c for c in STANDARD_CATEGORIES if c.lower() == normalized_cat.lower()), None)
        self.category = matched if matched else "Other"
        
        # Date: custom date or default to today's date
        self.date = date_str if date_str and date_str.strip() else date.today().isoformat()
        self.note = note.strip() if note else ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "date": self.date,
            "category": self.category,
            "amount": round(self.amount, 2),
            "note": self.note
        }


class BudgetTracker:
    def __init__(self, data_dir: str = "."):
        self.data_dir = data_dir
        self.csv_path = os.path.join(data_dir, "expenses.csv")
        self.settings_path = os.path.join(data_dir, "settings.json")
        
        self.monthly_budget: float = 2000.0  # default starting budget
        self.expenses: List[Expense] = []
        
        self.load_settings()
        self.load_from_csv()

    def set_monthly_budget(self, amount: float) -> float:
        """Sets the monthly budget. Validates amount >= 0."""
        if amount < 0:
            raise ValueError("Monthly budget cannot be negative.")
        self.monthly_budget = float(amount)
        self.save_settings()
        return self.monthly_budget

    def get_monthly_budget(self) -> float:
        return self.monthly_budget

    def add_expense(self, amount: float, category: str = "Other", date_str: Optional[str] = None, note: str = "") -> Expense:
        """Adds a new expense with validation and auto-saves to CSV."""
        expense = Expense(amount=amount, category=category, date_str=date_str, note=note)
        self.expenses.insert(0, expense)  # Add to top of list
        self.save_to_csv()
        return expense

    def edit_expense(self, expense_id: str, amount: float, category: str = "Other", date_str: Optional[str] = None, note: str = "") -> Optional[Expense]:
        """Edits an existing expense."""
        for idx, exp in enumerate(self.expenses):
            if exp.id == expense_id:
                updated = Expense(amount=amount, category=category, date_str=date_str, note=note, expense_id=expense_id)
                self.expenses[idx] = updated
                self.save_to_csv()
                return updated
        return None

    def delete_expense(self, expense_id: str) -> bool:
        """Deletes an expense by its ID."""
        initial_len = len(self.expenses)
        self.expenses = [exp for exp in self.expenses if exp.id != expense_id]
        if len(self.expenses) < initial_len:
            self.save_to_csv()
            return True
        return False

    def clear_all(self):
        """Clears all expenses."""
        self.expenses = []
        self.save_to_csv()

    def TotalSpent(self) -> float:
        """Calculates total spending dynamically."""
        return round(sum(exp.amount for exp in self.expenses), 2)

    def get_remaining_balance(self) -> float:
        """Calculates remaining balance (Monthly Budget - Total Spent)."""
        return round(self.monthly_budget - self.TotalSpent(), 2)

    def get_spending_percentage(self) -> float:
        """Returns the percentage of the budget spent."""
        if self.monthly_budget <= 0:
            return 100.0 if self.TotalSpent() > 0 else 0.0
        return round((self.TotalSpent() / self.monthly_budget) * 100, 1)

    def get_budget_status(self) -> Tuple[str, str]:
        """
        Determines financial status.
        Returns (status_label, status_code).
        Status codes: 'ok', 'near_limit', 'over_budget'
        """
        total = self.TotalSpent()
        budget = self.monthly_budget

        if budget <= 0:
            return ("No Budget Set", "no_budget")
        
        if total > budget:
            return ("Over Budget", "over_budget")
        elif total >= 0.8 * budget:
            return ("Near Limit", "near_limit")
        else:
            return ("Status: OK", "ok")

    def get_alerts(self) -> Optional[Dict[str, Any]]:
        """
        Generates dynamic alert notifications per PRD:
        - If spending reaches >= 80% of monthly budget -> 'Heads-up: You reached 80% of your budget.'
        - If spending exceeds monthly budget -> 'Warning: You exceeded your budget!'
        """
        total = self.TotalSpent()
        budget = self.monthly_budget

        if budget <= 0:
            return None

        if total > budget:
            return {
                "level": "danger",
                "type": "over_budget",
                "title": "Budget Exceeded",
                "message": "Warning: You exceeded your budget!",
                "over_amount": round(total - budget, 2),
                "percentage": self.get_spending_percentage()
            }
        elif total >= 0.8 * budget:
            return {
                "level": "warning",
                "type": "near_limit",
                "title": "Approaching Limit",
                "message": "Heads-up: You reached 80% of your budget.",
                "remaining": round(budget - total, 2),
                "percentage": self.get_spending_percentage()
            }
        return None

    def get_category_breakdown(self) -> Dict[str, Any]:
        """Aggregates expenses by category with amounts, percentages, and counts."""
        breakdown = {cat: {"amount": 0.0, "count": 0, "percentage": 0.0} for cat in STANDARD_CATEGORIES}
        total = self.TotalSpent()

        for exp in self.expenses:
            cat = exp.category if exp.category in breakdown else "Other"
            breakdown[cat]["amount"] += exp.amount
            breakdown[cat]["count"] += 1

        for cat, data in breakdown.items():
            data["amount"] = round(data["amount"], 2)
            data["percentage"] = round((data["amount"] / total * 100), 1) if total > 0 else 0.0

        return breakdown

    def get_summary(self) -> Dict[str, Any]:
        """Provides complete real-time dashboard metrics."""
        status_label, status_code = self.get_budget_status()
        total_spent = self.TotalSpent()
        remaining = self.get_remaining_balance()
        alert = self.get_alerts()
        breakdown = self.get_category_breakdown()
        spending_pct = self.get_spending_percentage()

        return {
            "monthly_budget": round(self.monthly_budget, 2),
            "total_spent": total_spent,
            "remaining_balance": remaining,
            "status_label": status_label,
            "status_code": status_code,
            "spending_percentage": spending_pct,
            "alert": alert,
            "category_breakdown": breakdown,
            "expense_count": len(self.expenses),
            "categories": STANDARD_CATEGORIES
        }

    def save_to_csv(self, filepath: Optional[str] = None) -> str:
        """Saves current expense records to CSV."""
        target_path = filepath or self.csv_path
        with open(target_path, mode="w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["id", "date", "category", "amount", "note"])
            for exp in self.expenses:
                writer.writerow([exp.id, exp.date, exp.category, f"{exp.amount:.2f}", exp.note])
        return target_path

    def load_from_csv(self, filepath: Optional[str] = None) -> int:
        """Loads records from CSV into memory, validating rows and defaulting invalid categories."""
        target_path = filepath or self.csv_path
        if not os.path.exists(target_path):
            return 0

        loaded_expenses = []
        with open(target_path, mode="r", newline="", encoding="utf-8") as csvfile:
            reader = csv.reader(csvfile)
            header = next(reader, None)
            
            # Identify columns
            for row in reader:
                if not row or len(row) < 3:
                    continue
                try:
                    # Check if ID exists in first column or row has 5 columns
                    if len(row) >= 5:
                        exp_id, exp_date, exp_cat, exp_amt, exp_note = row[0], row[1], row[2], row[3], row[4]
                    elif len(row) == 4:
                        exp_id, exp_date, exp_cat, exp_amt, exp_note = str(uuid.uuid4())[:8], row[0], row[1], row[2], row[3]
                    else:
                        exp_id, exp_date, exp_cat, exp_amt, exp_note = str(uuid.uuid4())[:8], row[0], row[1], row[2], ""
                    
                    amt_float = float(exp_amt)
                    if amt_float > 0:
                        loaded_expenses.append(
                            Expense(amount=amt_float, category=exp_cat, date_str=exp_date, note=exp_note, expense_id=exp_id)
                        )
                except (ValueError, TypeError):
                    continue

        self.expenses = loaded_expenses
        return len(self.expenses)

    def save_settings(self):
        """Persists monthly budget and user preferences."""
        data = {
            "monthly_budget": self.monthly_budget
        }
        with open(self.settings_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load_settings(self):
        """Loads budget and user settings from settings.json if exists."""
        if os.path.exists(self.settings_path):
            try:
                with open(self.settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "monthly_budget" in data and isinstance(data["monthly_budget"], (int, float)):
                        self.monthly_budget = float(data["monthly_budget"])
            except Exception:
                pass