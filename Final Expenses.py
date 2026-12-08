import os
import sqlite3
from datetime import datetime

from flask import (
    Flask, request, redirect, url_for,
    render_template_string, flash, g,
)

DB_FILE = os.environ.get("DB_FILE", "expenses.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))


# ------------------------------------------------------------------ Database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_FILE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT DEFAULT ''
        )
        """
    )
    conn.commit()
    conn.close()


# ------------------------------------------------------------------ Queries
def query_expenses(category=None, month=None):
    db = get_db()
    sql = "SELECT * FROM expenses WHERE 1=1"
    params = []
    if category:
        sql += " AND LOWER(category) = ?"
        params.append(category.lower())
    if month:
        sql += " AND date LIKE ?"
        params.append(f"{month}%")
    sql += " ORDER BY date DESC, id DESC"
    return [dict(r) for r in db.execute(sql, params).fetchall()]


def query_summary(month=None):
    db = get_db()
    sql = "SELECT category, SUM(amount) AS total FROM expenses"
    params = []
    if month:
        sql += " WHERE date LIKE ?"
        params.append(f"{month}%")
    sql += " GROUP BY category ORDER BY total DESC"
    rows = db.execute(sql, params).fetchall()
    return {r["category"]: round(r["total"], 2) for r in rows}


def query_categories():
    db = get_db()
    rows = db.execute(
        "SELECT DISTINCT category FROM expenses ORDER BY category"
    ).fetchall()
    return [r["category"] for r in rows]


def insert_expense(amount, category, description, date):
    db = get_db()
    cur = db.execute(
        "INSERT INTO expenses (date, category, amount, description) "
        "VALUES (?, ?, ?, ?)",
        (date, category, round(amount, 2), description),
    )
    db.commit()
    return cur.lastrowid


def delete_expense(expense_id):
    db = get_db()
    cur = db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    db.commit()
    return cur.rowcount > 0


# ------------------------------------------------------------------ HTML / CSS
HTML = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<meta name="theme-color" content="#2c3e50">
<title>Expense Tracker</title>
<style>
  :root {
    --bg: #f2f4f7;
    --card: #ffffff;
    --primary: #2c3e50;
    --accent: #3498db;
    --danger: #e74c3c;
    --muted: #7f8c8d;
    --border: #e1e4e8;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: #1a1a1a;
    font-size: 16px;
    padding-bottom: 88px;
    min-height: 100vh;
  }
  header {
    background: var(--primary);
    color: #fff;
    padding: 14px 16px;
    position: sticky;
    top: 0;
    z-index: 100;
    box-shadow: 0 2px 6px rgba(0,0,0,0.15);
  }
  header h1 { margin: 0; font-size: 18px; font-weight: 600; letter-spacing: 0.3px; }
  .container { max-width: 520px; margin: 0 auto; padding: 12px; }

  .card {
    background: var(--card);
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 10px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  }
  .field { margin-bottom: 12px; }
  .field label {
    display: block; font-size: 13px; color: var(--muted);
    margin-bottom: 6px; font-weight: 500;
  }
  .field input, .field select {
    width: 100%;
    padding: 12px 14px;
    font-size: 16px;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: #fafbfc;
    outline: none;
    -webkit-appearance: none;
  }
  .field input:focus, .field select:focus {
    border-color: var(--accent); background: #fff;
  }
  .btn {
    display: inline-block; width: 100%;
    padding: 14px; font-size: 16px; font-weight: 600;
    border: none; border-radius: 10px; cursor: pointer;
    transition: opacity 0.15s;
  }
  .btn:active { opacity: 0.75; }
  .btn-primary { background: var(--accent); color: #fff; }
  .btn-secondary { background: #eef1f4; color: var(--primary); }

  .expense-card {
    background: var(--card);
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
    display: flex; align-items: center; gap: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  }
  .expense-body { flex: 1; min-width: 0; }
  .expense-cat { font-weight: 600; font-size: 15px; margin-bottom: 3px; }
  .expense-desc {
    color: var(--muted); font-size: 13px;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .expense-date { color: var(--muted); font-size: 12px; margin-top: 3px; }
  .expense-amount {
    font-weight: 700; font-size: 16px;
    color: var(--primary); white-space: nowrap;
  }
  .delete-btn {
    background: transparent;
    border: 1px solid var(--danger);
    color: var(--danger);
    padding: 8px 10px;
    border-radius: 8px;
    font-size: 13px;
    cursor: pointer;
    min-width: 44px; min-height: 44px;
  }

  .summary-row {
    display: flex; justify-content: space-between;
    padding: 12px 14px;
    background: var(--card);
    border-radius: 10px;
    margin-bottom: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    font-size: 15px;
  }
  .summary-total {
    background: var(--primary); color: #fff;
    padding: 16px; border-radius: 12px;
    display: flex; justify-content: space-between;
    font-size: 18px; font-weight: 700;
    margin-top: 12px;
  }

  nav.tabbar {
    position: fixed; bottom: 0; left: 0; right: 0;
    background: #fff;
    display: flex;
    border-top: 1px solid var(--border);
    padding-bottom: env(safe-area-inset-bottom);
    z-index: 100;
    box-shadow: 0 -2px 8px rgba(0,0,0,0.06);
  }
  nav.tabbar a {
    flex: 1; text-align: center;
    padding: 16px 4px;
    color: var(--muted); text-decoration: none;
    font-size: 14px; font-weight: 500;
  }
  nav.tabbar a.active {
    color: var(--accent);
    box-shadow: inset 0 3px 0 var(--accent);
  }

  .empty { text-align: center; color: var(--muted); padding: 40px 20px; font-size: 14px; }
  .filter-row { display: flex; gap: 8px; margin-bottom: 12px; }
  .filter-row .field { flex: 1; margin-bottom: 0; }

  .flash {
    background: #d4edda; color: #155724;
    padding: 10px 14px; border-radius: 10px;
    margin-bottom: 10px; font-size: 14px;
  }
  .flash.error { background: #f8d7da; color: #721c24; }
</style>
</head>
<body>
<header><h1>Expense Tracker</h1></header>
<div class="container">
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for cat, msg in messages %}
      <div class="flash {{ 'error' if cat == 'error' }}">{{ msg }}</div>
    {% endfor %}
  {% endwith %}

  {% if tab == 'add' %}
    <div class="card">
      <form method="post" action="{{ url_for('add') }}">
        <div class="field">
          <label for="amount">Amount</label>
          <input id="amount" name="amount" type="number" step="0.01" min="0.01"
                 inputmode="decimal" placeholder="0.00" required autofocus>
        </div>
        <div class="field">
          <label for="category">Category</label>
          <input id="category" name="category" list="categories"
                 placeholder="Food, Rent, Transport..." required>
          <datalist id="categories">
            {% for c in categories %}<option value="{{ c }}">{% endfor %}
          </datalist>
        </div>
        <div class="field">
          <label for="description">Description (optional)</label>
          <input id="description" name="description" placeholder="Lunch with team">
        </div>
        <div class="field">
          <label for="date">Date (leave blank for today)</label>
          <input id="date" name="date" type="date">
        </div>
        <button class="btn btn-primary" type="submit">Add Expense</button>
      </form>
    </div>

  {% elif tab == 'list' %}
    <form method="get" action="{{ url_for('index') }}" class="card">
      <input type="hidden" name="tab" value="list">
      <div class="filter-row">
        <div class="field">
          <label for="fcategory">Category</label>
          <select id="fcategory" name="category">
            <option value="">All</option>
            {% for c in categories %}
              <option value="{{ c }}" {{ 'selected' if c == category_filter }}>{{ c }}</option>
            {% endfor %}
          </select>
        </div>
        <div class="field">
          <label for="fmonth">Month</label>
          <input id="fmonth" name="month" type="month" value="{{ month_filter }}">
        </div>
      </div>
      <div class="filter-row">
        <button class="btn btn-primary" type="submit">Apply</button>
        <a class="btn btn-secondary" href="{{ url_for('index', tab='list') }}"
           style="text-align:center; text-decoration:none;">Clear</a>
      </div>
    </form>

    {% if expenses %}
      {% for e in expenses %}
        <div class="expense-card">
          <div class="expense-body">
            <div class="expense-cat">{{ e.category }}</div>
            {% if e.description %}<div class="expense-desc">{{ e.description }}</div>{% endif %}
            <div class="expense-date">{{ e.date }}</div>
          </div>
          <div class="expense-amount">{{ '%.2f'|format(e.amount) }}</div>
          <form method="post" action="{{ url_for('delete', eid=e.id) }}"
                onsubmit="return confirm('Delete this expense?');">
            <button class="delete-btn" type="submit">Delete</button>
          </form>
        </div>
      {% endfor %}
      <div class="summary-total">
        <span>Total</span>
        <span>{{ '%.2f'|format(total) }}</span>
      </div>
    {% else %}
      <div class="empty">No expenses match this filter.</div>
    {% endif %}

  {% else %}
    <form method="get" action="{{ url_for('index') }}" class="card">
      <input type="hidden" name="tab" value="summary">
      <div class="field">
        <label for="smonth">Month (blank = all time)</label>
        <input id="smonth" name="month" type="month" value="{{ month_filter }}">
      </div>
      <button class="btn btn-primary" type="submit">Show Summary</button>
    </form>

    {% if summary %}
      {% for cat, amt in summary.items() %}
        <div class="summary-row">
          <span>{{ cat }}</span>
          <span><strong>{{ '%.2f'|format(amt) }}</strong></span>
        </div>
      {% endfor %}
      <div class="summary-total">
        <span>Total</span>
        <span>{{ '%.2f'|format(summary_total) }}</span>
      </div>
    {% else %}
      <div class="empty">No data yet. Add an expense first.</div>
    {% endif %}
  {% endif %}
</div>

<nav class="tabbar">
  <a href="{{ url_for('index', tab='add') }}"     class="{{ 'active' if tab == 'add' }}">Add</a>
  <a href="{{ url_for('index', tab='list') }}"    class="{{ 'active' if tab == 'list' }}">Expenses</a>
  <a href="{{ url_for('index', tab='summary') }}" class="{{ 'active' if tab == 'summary' }}">Summary</a>
</nav>
</body>
</html>
"""


# ------------------------------------------------------------------ Routes
@app.route("/")
def index():
    tab = request.args.get("tab", "add")
    if tab not in ("add", "list", "summary"):
        tab = "add"

    category_filter = request.args.get("category", "").strip()
    month_filter = request.args.get("month", "").strip()

    expenses = query_expenses(
        category=category_filter or None,
        month=month_filter or None,
    )
    summary = query_summary(month=month_filter or None)
    total = round(sum(e["amount"] for e in expenses), 2)
    summary_total = round(sum(summary.values()), 2)

    return render_template_string(
        HTML,
        tab=tab,
        expenses=expenses,
        summary=summary,
        total=total,
        summary_total=summary_total,
        categories=query_categories(),
        category_filter=category_filter,
        month_filter=month_filter,
    )


@app.route("/add", methods=["POST"])
def add():
    try:
        amount = float(request.form.get("amount", ""))
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash("Enter a valid positive amount.", "error")
        return redirect(url_for("index", tab="add"))

    category = request.form.get("category", "").strip() or "Other"
    desc = request.form.get("description", "").strip()
    date = request.form.get("date", "").strip() or datetime.now().strftime("%Y-%m-%d")

    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        flash("Invalid date format. Use YYYY-MM-DD.", "error")
        return redirect(url_for("index", tab="add"))

    insert_expense(amount, category.title(), desc, date)
    flash(f"Added {category.title()} {amount:.2f}", "success")
    return redirect(url_for("index", tab="list"))


@app.route("/delete/<int:eid>", methods=["POST"])
def delete(eid):
    if delete_expense(eid):
        flash("Expense deleted.", "success")
    else:
        flash("Expense not found.", "error")
    return redirect(url_for("index", tab="list"))


# ------------------------------------------------------------------ Entrypoint
init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)