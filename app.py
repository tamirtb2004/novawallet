"""
novawallet - Flask Web Application
Provides REST API & Modern FinTech Dashboard Server.
"""

import os
from flask import Flask, render_template, request, jsonify, send_file, Response
from budget_tracker import BudgetTracker, STANDARD_CATEGORIES

app = Flask(__name__)
tracker = BudgetTracker(data_dir=os.path.dirname(os.path.abspath(__file__)))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/summary", methods=["GET"])
def get_summary():
    return jsonify(tracker.get_summary())


@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip().lower()
    sort_by = request.args.get("sort_by", "date_desc")

    results = [exp.to_dict() for exp in tracker.expenses]

    # Filter by category
    if category and category != "All":
        results = [e for e in results if e["category"].lower() == category.lower()]

    # Search filter (note or category or amount)
    if search:
        results = [
            e for e in results
            if search in e["note"].lower()
            or search in e["category"].lower()
            or search in str(e["amount"])
            or search in e["date"]
        ]

    # Sorting
    if sort_by == "date_asc":
        results.sort(key=lambda x: x["date"])
    elif sort_by == "amount_desc":
        results.sort(key=lambda x: x["amount"], reverse=True)
    elif sort_by == "amount_asc":
        results.sort(key=lambda x: x["amount"])
    else:  # default date_desc
        results.sort(key=lambda x: x["date"], reverse=True)

    return jsonify({
        "expenses": results,
        "total_count": len(results),
        "summary": tracker.get_summary()
    })


@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = request.get_json() or {}
    amount = data.get("amount")
    category = data.get("category", "Other")
    date_str = data.get("date")
    note = data.get("note", "")

    if amount is None:
        return jsonify({"success": False, "error": "Amount is required."}), 400

    try:
        amount = float(amount)
        if amount <= 0:
            return jsonify({"success": False, "error": "Amount must be greater than 0."}), 400
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid numerical amount."}), 400

    try:
        new_expense = tracker.add_expense(amount=amount, category=category, date_str=date_str, note=note)
        return jsonify({
            "success": True,
            "message": "Expense added successfully!",
            "expense": new_expense.to_dict(),
            "summary": tracker.get_summary()
        }), 201
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/expenses/<expense_id>", methods=["PUT"])
def edit_expense(expense_id):
    data = request.get_json() or {}
    amount = data.get("amount")
    category = data.get("category", "Other")
    date_str = data.get("date")
    note = data.get("note", "")

    try:
        amount = float(amount)
        if amount <= 0:
            return jsonify({"success": False, "error": "Amount must be greater than 0."}), 400
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid numerical amount."}), 400

    updated = tracker.edit_expense(expense_id, amount=amount, category=category, date_str=date_str, note=note)
    if not updated:
        return jsonify({"success": False, "error": "Expense not found."}), 404

    return jsonify({
        "success": True,
        "message": "Expense updated successfully!",
        "expense": updated.to_dict(),
        "summary": tracker.get_summary()
    })


@app.route("/api/expenses/<expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    deleted = tracker.delete_expense(expense_id)
    if not deleted:
        return jsonify({"success": False, "error": "Expense not found."}), 404

    return jsonify({
        "success": True,
        "message": "Expense deleted successfully!",
        "summary": tracker.get_summary()
    })


@app.route("/api/budget", methods=["POST"])
def update_budget():
    data = request.get_json() or {}
    amount = data.get("amount")

    if amount is None:
        return jsonify({"success": False, "error": "Budget amount is required."}), 400

    try:
        amount = float(amount)
        if amount < 0:
            return jsonify({"success": False, "error": "Budget cannot be negative."}), 400
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid budget value."}), 400

    tracker.set_monthly_budget(amount)
    return jsonify({
        "success": True,
        "message": f"Monthly budget set to ${amount:,.2f}",
        "summary": tracker.get_summary()
    })


@app.route("/api/export-csv", methods=["GET"])
def export_csv():
    """Generates and downloads expenses.csv."""
    tracker.save_to_csv()
    return send_file(
        tracker.csv_path,
        mimetype="text/csv",
        as_attachment=True,
        download_name="expenses.csv"
    )


@app.route("/api/import-csv", methods=["POST"])
def import_csv():
    """Imports expenses from uploaded CSV file or reloads existing expenses.csv."""
    if "file" in request.files:
        uploaded_file = request.files["file"]
        if uploaded_file.filename != "":
            # Save temporarily and load
            temp_path = os.path.join(tracker.data_dir, "temp_uploaded_expenses.csv")
            uploaded_file.save(temp_path)
            count = tracker.load_from_csv(temp_path)
            tracker.save_to_csv()
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return jsonify({
                "success": True,
                "message": f"Successfully imported {count} records from uploaded CSV.",
                "count": count,
                "summary": tracker.get_summary()
            })

    # Default fallback: reload existing expenses.csv from disk
    count = tracker.load_from_csv()
    return jsonify({
        "success": True,
        "message": f"Reloaded {count} records from expenses.csv.",
        "count": count,
        "summary": tracker.get_summary()
    })


@app.route("/api/load-sample-data", methods=["POST"])
def load_sample_data():
    """Loads realistic sample data for testing/demoing novawallet."""
    tracker.clear_all()
    tracker.set_monthly_budget(2500.0)
    
    samples = [
        {"amount": 120.50, "category": "Food", "date": "2026-08-01", "note": "Weekly grocery shopping"},
        {"amount": 45.00, "category": "Transport", "date": "2026-08-03", "note": "Subway transit pass"},
        {"amount": 75.00, "category": "Bills", "date": "2026-08-05", "note": "High-speed Internet bill"},
        {"amount": 35.00, "category": "Entertainment", "date": "2026-08-08", "note": "Cinema IMAX tickets"},
        {"amount": 180.00, "category": "Bills", "date": "2026-08-10", "note": "Electric & power utility"},
        {"amount": 62.40, "category": "Food", "date": "2026-08-12", "note": "Dinner with friends"},
        {"amount": 25.00, "category": "Other", "date": "2026-08-14", "note": "Notebook & stationery"},
        {"amount": 55.00, "category": "Transport", "date": "2026-08-16", "note": "Fuel refill"},
        {"amount": 89.90, "category": "Food", "date": "2026-08-18", "note": "Organic market haul"},
        {"amount": 40.00, "category": "Entertainment", "date": "2026-08-19", "note": "Streaming subscriptions"}
    ]
    
    for s in samples:
        tracker.add_expense(s["amount"], s["category"], s["date"], s["note"])

    return jsonify({
        "success": True,
        "message": f"Loaded {len(samples)} sample transactions with $2,500.00 budget!",
        "summary": tracker.get_summary()
    })


@app.route("/api/clear-data", methods=["POST"])
def clear_data():
    """Clears all records."""
    tracker.clear_all()
    return jsonify({
        "success": True,
        "message": "All expense records cleared.",
        "summary": tracker.get_summary()
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)