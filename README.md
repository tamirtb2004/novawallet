# novawallet 💳

> **Smart Budget & Expense Tracker Web Application**  
> Built with Python (Flask), modern FinTech UI (Deep Slate `#0F172A`), Chart.js analytics, and CSV data persistence.

---

## 🌟 Features

- **Header & Live Status System**:
  - Displays real-time financial health pill badge (`🟢 Status: OK`, `🟡 Near Limit`, `🔴 Over Budget`).
  - Budget settings modal with instant target reconfiguration.
- **Top Metrics Row (3-Card Grid)**:
  - **Monthly Budget**: Current spending ceiling with quick edit trigger.
  - **Total Spent**: Live aggregated spending with percentage progress meter.
  - **Remaining Balance**: Dynamic remaining funds with adaptive color shifts (Emerald, Amber, Crimson).
- **Automated Budget Alert Banner (PRD 3.C)**:
  - Triggered at $\ge 80\%$ budget: *"Heads-up: You reached 80% of your budget."*
  - Triggered at $> 100\%$ budget: *"Warning: You exceeded your budget!"*
- **Split-Column Dashboard**:
  - **Left**: Add Expense form with date selector, category dropdown (`Food`, `Transport`, `Entertainment`, `Bills`, `Other`), amount validation ($>0$), and note.
  - **Right**: Category analytics with interactive Donut Chart (Chart.js) and progress bars showing spending share.
- **Data Management & Persistence (PRD 3.E)**:
  - Search, category filter, and multi-mode sorting (Newest/Oldest/Highest/Lowest).
  - **Save to CSV**: Instant export to `expenses.csv`.
  - **Load from CSV**: Upload or reload from `expenses.csv`.
  - Automatic background persistence to `expenses.csv` on every transaction.

---

## 🚀 Quick Start

### Option 1: Double click `run.bat`
Simply double-click `run.bat` on Windows.

### Option 2: Run via Command Line
```powershell
# Run the application
uv run python app.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

---

## 🧪 Running Tests

```powershell
uv run pytest -v
```
All 18 automated tests will run and verify calculations, alert triggers, validations, and CSV persistence.