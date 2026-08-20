/**
 * novawallet - Frontend Application Logic
 * Clean, structured developer implementation for Smart Budget & Expense Tracker.
 */

document.addEventListener("DOMContentLoaded", () => {
    // State
    let currentSummary = null;
    let currentExpenses = [];
    let donutChart = null;

    // DOM Elements
    const statusBadge = document.getElementById("statusBadge");
    const statusText = document.getElementById("statusText");

    const valBudget = document.getElementById("valBudget");
    const valSpent = document.getElementById("valSpent");
    const valRemaining = document.getElementById("valRemaining");
    const spendProgressFill = document.getElementById("spendProgressFill");
    const spendPercent = document.getElementById("spendPercent");
    const remainingSubtext = document.getElementById("remainingSubtext");
    const badgeHealth = document.getElementById("badgeHealth");

    const alertBannerContainer = document.getElementById("alertBannerContainer");
    const alertBanner = document.getElementById("alertBanner");
    const alertTitle = document.getElementById("alertTitle");
    const alertMessage = document.getElementById("alertMessage");
    const alertDismiss = document.getElementById("alertDismiss");

    const addExpenseForm = document.getElementById("addExpenseForm");
    const expDate = document.getElementById("expDate");
    const expCategory = document.getElementById("expCategory");
    const expAmount = document.getElementById("expAmount");
    const expNote = document.getElementById("expNote");

    const chartCenterTotal = document.getElementById("chartCenterTotal");
    const categoryBarsList = document.getElementById("categoryBarsList");

    const expensesTableBody = document.getElementById("expensesTableBody");
    const tableEmptyState = document.getElementById("tableEmptyState");
    const historyCount = document.getElementById("historyCount");
    const tableSearch = document.getElementById("tableSearch");
    const filterCategory = document.getElementById("filterCategory");
    const sortBy = document.getElementById("sortBy");

    const btnSaveCsv = document.getElementById("btnSaveCsv");
    const csvFileInput = document.getElementById("csvFileInput");
    const btnClearData = document.getElementById("btnClearData");
    const btnLoadSample = document.getElementById("btnLoadSample");

    const budgetModal = document.getElementById("budgetModal");
    const budgetForm = document.getElementById("budgetForm");
    const inputMonthlyBudget = document.getElementById("inputMonthlyBudget");
    const btnEditBudget = document.getElementById("btnEditBudget");
    const btnQuickEditBudget = document.getElementById("btnQuickEditBudget");
    const btnModalClose = document.getElementById("btnModalClose");
    const btnModalCancel = document.getElementById("btnModalCancel");

    // Initialize Default Date to Today
    const today = new Date().toISOString().split("T")[0];
    expDate.value = today;

    // =========================================================================
    // API & Data Fetching
    // =========================================================================

    async function fetchExpenses() {
        try {
            const category = filterCategory.value;
            const search = tableSearch.value.trim();
            const sort = sortBy.value;

            const url = `/api/expenses?category=${encodeURIComponent(category)}&search=${encodeURIComponent(search)}&sort_by=${encodeURIComponent(sort)}`;
            const res = await fetch(url);
            if (!res.ok) throw new Error("Failed to fetch expenses");
            const data = await res.json();

            currentExpenses = data.expenses || [];
            currentSummary = data.summary || {};

            renderDashboard(currentSummary);
            renderTable(currentExpenses);
        } catch (err) {
            console.error("Error loading expenses:", err);
            showToast("Failed to load records from server.", "danger");
        }
    }

    // =========================================================================
    // Rendering Logic
    // =========================================================================

    function formatCurrency(val) {
        return new Intl.NumberFormat("en-US", {
            style: "currency",
            currency: "USD",
            minimumFractionDigits: 2
        }).format(val || 0);
    }

    function renderDashboard(summary) {
        if (!summary) return;

        const budget = summary.monthly_budget || 0;
        const spent = summary.total_spent || 0;
        const remaining = summary.remaining_balance || 0;
        const pct = summary.spending_percentage || 0;

        valBudget.textContent = formatCurrency(budget);
        valSpent.textContent = formatCurrency(spent);
        valRemaining.textContent = formatCurrency(remaining);
        chartCenterTotal.textContent = `${formatCurrency(spent)} Total`;

        // Progress Bar
        const boundedPct = Math.min(pct, 100);
        spendProgressFill.style.width = `${boundedPct}%`;
        spendPercent.textContent = `${pct}% of budget`;

        // Progress Bar & Remaining Balance Card Styling
        spendProgressFill.classList.remove("fill-warning", "fill-danger");
        badgeHealth.className = "status-badge";

        if (summary.status_code === "over_budget") {
            spendProgressFill.classList.add("fill-danger");
            badgeHealth.classList.add("status-over_budget");
            badgeHealth.textContent = "Over Budget";
            remainingSubtext.textContent = `Exceeded limit by ${formatCurrency(Math.abs(remaining))}`;
        } else if (summary.status_code === "near_limit") {
            spendProgressFill.classList.add("fill-warning");
            badgeHealth.classList.add("status-near_limit");
            badgeHealth.textContent = "Near Limit";
            remainingSubtext.textContent = `${formatCurrency(remaining)} remaining`;
        } else {
            badgeHealth.classList.add("status-ok");
            badgeHealth.textContent = "OK";
            remainingSubtext.textContent = "Within monthly allocation";
        }

        // Live Header Status Badge
        statusBadge.className = "status-badge";
        if (summary.status_code === "over_budget") {
            statusBadge.classList.add("status-over_budget");
            statusText.textContent = "Over Budget";
        } else if (summary.status_code === "near_limit") {
            statusBadge.classList.add("status-near_limit");
            statusText.textContent = "Near Limit (≥80%)";
        } else {
            statusBadge.classList.add("status-ok");
            statusText.textContent = "Status: OK";
        }

        // Alert Banner (PRD 3.C)
        renderAlertBanner(summary.alert);

        // Category Analytics
        renderAnalytics(summary.category_breakdown, spent);
    }

    function renderAlertBanner(alert) {
        if (!alert) {
            alertBannerContainer.classList.add("hidden");
            return;
        }

        alertBannerContainer.classList.remove("hidden");
        alertBanner.className = `alert-box alert-${alert.level === "danger" ? "danger" : "warning"}-theme`;
        alertTitle.textContent = alert.level === "danger" ? "Budget Exceeded:" : "Notice:";
        alertMessage.textContent = alert.message;
    }

    function renderAnalytics(breakdown, totalSpent) {
        if (!breakdown) return;

        const categories = ["Food", "Transport", "Entertainment", "Bills", "Other"];
        const colors = {
            Food: "#ea580c",
            Transport: "#0284c7",
            Entertainment: "#7c3aed",
            Bills: "#2563eb",
            Other: "#64748b"
        };

        const chartData = categories.map(cat => breakdown[cat]?.amount || 0);
        const hasData = chartData.some(amt => amt > 0);

        // Chart.js Donut
        const ctx = document.getElementById("categoryChart").getContext("2d");
        if (donutChart) {
            donutChart.destroy();
        }

        donutChart = new Chart(ctx, {
            type: "doughnut",
            data: {
                labels: categories,
                datasets: [{
                    data: hasData ? chartData : [1],
                    backgroundColor: hasData 
                        ? categories.map(cat => colors[cat])
                        : ["#e5e7eb"],
                    borderColor: "#ffffff",
                    borderWidth: 2,
                    hoverOffset: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "70%",
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        enabled: hasData,
                        callbacks: {
                            label: function (ctx) {
                                const val = ctx.raw || 0;
                                const pct = totalSpent > 0 ? ((val / totalSpent) * 100).toFixed(1) : 0;
                                return ` ${ctx.label}: ${formatCurrency(val)} (${pct}%)`;
                            }
                        }
                    }
                }
            }
        });

        // Category Bars
        categoryBarsList.innerHTML = "";
        categories.forEach(cat => {
            const data = breakdown[cat] || { amount: 0, percentage: 0 };
            const row = document.createElement("div");
            row.className = "cat-row";
            row.innerHTML = `
                <div class="cat-row-info">
                    <span>${cat}</span>
                    <span>${formatCurrency(data.amount)} (${data.percentage}%)</span>
                </div>
                <div class="cat-bar-bg">
                    <div class="cat-bar-bar cat-${cat}" style="width: ${data.percentage}%;"></div>
                </div>
            `;
            categoryBarsList.appendChild(row);
        });
    }

    function renderTable(expenses) {
        historyCount.textContent = expenses.length;
        expensesTableBody.innerHTML = "";

        if (expenses.length === 0) {
            tableEmptyState.classList.remove("hidden");
            return;
        }

        tableEmptyState.classList.add("hidden");

        expenses.forEach(exp => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="color: var(--text-secondary);">${exp.date}</td>
                <td>
                    <span class="cat-tag cat-tag-${exp.category}">
                        ${exp.category}
                    </span>
                </td>
                <td>
                    ${exp.note ? escapeHtml(exp.note) : '<span style="color: var(--text-muted); font-style: italic;">No description</span>'}
                </td>
                <td class="amount-text">
                    ${formatCurrency(exp.amount)}
                </td>
                <td class="text-center">
                    <button class="btn-delete-item" data-id="${exp.id}" title="Delete record">
                        Delete
                    </button>
                </td>
            `;
            expensesTableBody.appendChild(tr);
        });

        // Delete Event Listeners
        document.querySelectorAll(".btn-delete-item").forEach(btn => {
            btn.addEventListener("click", async () => {
                const id = btn.getAttribute("data-id");
                await deleteExpense(id);
            });
        });
    }

    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    // =========================================================================
    // Actions & Event Handlers
    // =========================================================================

    // Add Expense
    addExpenseForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        const amountVal = parseFloat(expAmount.value);
        if (isNaN(amountVal) || amountVal <= 0) {
            showToast("Amount must be greater than 0.", "warning");
            expAmount.focus();
            return;
        }

        const payload = {
            amount: amountVal,
            category: expCategory.value,
            date: expDate.value || today,
            note: expNote.value.trim()
        };

        try {
            const res = await fetch("/api/expenses", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });

            const data = await res.json();
            if (!res.ok || !data.success) {
                throw new Error(data.error || "Failed to add expense");
            }

            showToast(`Added ${payload.category} expense of ${formatCurrency(payload.amount)}`, "success");

            // Reset form
            expAmount.value = "";
            expNote.value = "";
            expDate.value = today;

            fetchExpenses();
        } catch (err) {
            console.error("Add expense error:", err);
            showToast(err.message, "danger");
        }
    });

    // Delete Expense
    async function deleteExpense(id) {
        try {
            const res = await fetch(`/api/expenses/${id}`, { method: "DELETE" });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to delete expense");

            showToast("Expense record removed.", "info");
            fetchExpenses();
        } catch (err) {
            console.error("Delete error:", err);
            showToast(err.message, "danger");
        }
    }

    // Filters & Search
    tableSearch.addEventListener("input", () => fetchExpenses());
    filterCategory.addEventListener("change", () => fetchExpenses());
    sortBy.addEventListener("change", () => fetchExpenses());

    // Dismiss Alert
    alertDismiss.addEventListener("click", () => {
        alertBannerContainer.classList.add("hidden");
    });

    // Save to CSV Notification
    btnSaveCsv.addEventListener("click", () => {
        showToast("Exporting expenses.csv...", "info");
    });

    // Load from CSV File Upload
    csvFileInput.addEventListener("change", async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch("/api/import-csv", {
                method: "POST",
                body: formData
            });
            const data = await res.json();
            if (!res.ok || !data.success) throw new Error(data.error || "Failed to import CSV");

            showToast(data.message, "success");
            csvFileInput.value = "";
            fetchExpenses();
        } catch (err) {
            console.error("CSV import error:", err);
            showToast(err.message, "danger");
        }
    });

    // Load Demo Data
    btnLoadSample.addEventListener("click", async () => {
        try {
            const res = await fetch("/api/load-sample-data", { method: "POST" });
            const data = await res.json();
            if (!res.ok) throw new Error("Failed to load sample data");

            showToast(data.message, "success");
            fetchExpenses();
        } catch (err) {
            showToast(err.message, "danger");
        }
    });

    // Clear All Records
    btnClearData.addEventListener("click", async () => {
        if (!confirm("Are you sure you want to clear all transaction records?")) return;

        try {
            const res = await fetch("/api/clear-data", { method: "POST" });
            const data = await res.json();
            if (!res.ok) throw new Error("Failed to clear data");

            showToast(data.message, "info");
            fetchExpenses();
        } catch (err) {
            showToast(err.message, "danger");
        }
    });

    // =========================================================================
    // Budget Modal Logic
    // =========================================================================

    function openBudgetModal() {
        if (currentSummary) {
            inputMonthlyBudget.value = currentSummary.monthly_budget;
        }
        budgetModal.classList.remove("hidden");
        inputMonthlyBudget.focus();
    }

    function closeBudgetModal() {
        budgetModal.classList.add("hidden");
    }

    btnEditBudget.addEventListener("click", openBudgetModal);
    btnQuickEditBudget.addEventListener("click", openBudgetModal);
    btnModalClose.addEventListener("click", closeBudgetModal);
    btnModalCancel.addEventListener("click", closeBudgetModal);

    budgetForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const budgetVal = parseFloat(inputMonthlyBudget.value);
        if (isNaN(budgetVal) || budgetVal < 0) {
            showToast("Please enter a valid non-negative budget.", "warning");
            return;
        }

        try {
            const res = await fetch("/api/budget", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ amount: budgetVal })
            });
            const data = await res.json();
            if (!res.ok || !data.success) throw new Error(data.error || "Failed to update budget");

            showToast(data.message, "success");
            closeBudgetModal();
            fetchExpenses();
        } catch (err) {
            showToast(err.message, "danger");
        }
    });

    // Close on Escape
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && !budgetModal.classList.contains("hidden")) {
            closeBudgetModal();
        }
    });

    // =========================================================================
    // Notification Toast System
    // =========================================================================

    function showToast(message, type = "info") {
        const toastContainer = document.getElementById("toastContainer");
        const toast = document.createElement("div");
        toast.className = `toast-msg toast-${type}`;
        toast.textContent = message;

        toastContainer.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = "0";
            toast.style.transition = "opacity 0.2s ease";
            setTimeout(() => toast.remove(), 250);
        }, 3000);
    }

    // Initial load
    fetchExpenses();
});