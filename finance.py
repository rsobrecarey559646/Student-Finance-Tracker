"""Calculations and validation (the rules of the system)."""
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from models import Allowance, Expense, SavingsEntry

SOURCES = ["Parents", "Scholarship", "Daily Allowance"]
CATEGORIES = ["Food", "Transportation", "School Supplies", "Personal Needs", "Others"]
TABLES = {"Allowance": "allowances", "Expense": "expenses", "Savings": "savings_entries"}


def parse_money(text):
    """Turn text such as '150.50' into 15050 centavos."""
    try:
        value = Decimal(text.strip().replace(",", ""))
    except InvalidOperation:
        raise ValueError("Enter a valid number for the amount.")
    if not value.is_finite() or not 0 < value <= 100_000_000 or value != round(value, 2):
        raise ValueError("Amount must be positive, up to 2 decimals, and realistic.")
    return int(value * 100)


def check_date(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValueError("Use a real date in YYYY-MM-DD format.")


def peso(centavos):
    return f"₱{centavos / 100:,.2f}"


class FinanceManager:
    def __init__(self, db):
        self.db = db

    def goals(self):
        return {row["id"]: row for row in self.db.select("savings_goals")}

    def records(self):
        """All transactions as objects, newest first."""
        goals = self.goals()
        items = [Allowance(r["amount"], r["date"], r["source"], r["id"])
                 for r in self.db.select("allowances")]
        items += [Expense(r["amount"], r["date"], r["description"], r["category"], r["id"])
                  for r in self.db.select("expenses")]
        items += [SavingsEntry(r["amount"], r["date"], r["goal_id"], goals[r["goal_id"]]["name"], r["id"])
                  for r in self.db.select("savings_entries")]
        return sorted(items, key=lambda item: (item.date, item.record_id or 0), reverse=True)

    def totals(self, month=""):
        """Totals for one month (YYYY-MM), or for all time if month is blank."""
        result = {"Allowance": 0, "Expense": 0, "Savings": 0, "Balance": 0}
        for record in self.records():
            if record.date.startswith(month):
                result[record.kind] += record.amount
                result["Balance"] += record.balance_effect()   # polymorphism
        return result

    def _check_balance(self, kind, record_id, new_effect):
        """Block any change that would make the balance negative."""
        old_effect = sum(r.balance_effect() for r in self.records()
                         if r.kind == kind and r.record_id == record_id)
        if self.totals()["Balance"] - old_effect + new_effect < 0:
            raise ValueError("Not enough balance for this change.")

    def save(self, record):
        """Add a new record, or update it if it already has an id."""
        self._check_balance(record.kind, record.record_id, record.balance_effect())
        data = {"amount": record.amount, "date": record.date}
        if record.kind == "Allowance":
            data["source"] = record.source
        elif record.kind == "Expense":
            data.update(description=record.description, category=record.category)
        else:
            data["goal_id"] = record.goal_id
        if record.record_id is None:
            self.db.insert(TABLES[record.kind], data)
        else:
            self.db.update(TABLES[record.kind], record.record_id, data)

    def delete(self, kind, record_id):
        self._check_balance(kind, record_id, 0)
        self.db.delete(TABLES[kind], record_id)

    # ----- savings -----
    def add_goal(self, name, target):
        if not name.strip():
            raise ValueError("Enter a goal name.")
        self.db.insert("savings_goals", {"name": name.strip(), "target": target})

    def saved(self, goal_id):
        return sum(r["amount"] for r in self.db.select("savings_entries") if r["goal_id"] == goal_id)

    def move_savings(self, goal_id, amount, day):
        if self.saved(goal_id) + amount < 0:
            raise ValueError("You cannot withdraw more than this goal holds.")
        self.save(SavingsEntry(amount, day, goal_id, self.goals()[goal_id]["name"]))

    def delete_goal(self, goal_id):
        if self.saved(goal_id) != 0:
            raise ValueError("Withdraw all money before deleting this goal.")
        self.db.delete("savings_entries", goal_id, "goal_id")
        self.db.delete("savings_goals", goal_id)

    # ----- budgets -----
    def set_budget(self, period, amount):
        self.db.insert("budgets", {"period": period, "amount": amount})

    def budget_status(self, period):
        """Return (budget limit, amount spent this week or month)."""
        limit = {r["period"]: r["amount"] for r in self.db.select("budgets")}.get(period, 0)
        today = date.today()
        if period == "Weekly":
            start = today - timedelta(days=today.weekday())   # Monday
            end = start + timedelta(days=6)
        else:
            start = today.replace(day=1)
            end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        spent = sum(r.amount for r in self.records()
                    if r.kind == "Expense" and start.isoformat() <= r.date <= end.isoformat())
        return limit, spent
