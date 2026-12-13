"""Dashboard, Budget, Savings and Transactions screens."""
from datetime import date
from tkinter import ttk, messagebox
from finance import CATEGORIES, parse_money, check_date, peso
from gui import BasePage


class DashboardPage(BasePage):
    title = "Dashboard"

    def build(self):
        cards = self.row()
        self.cards = {}
        for name in ("Total Allowance", "Total Expenses", "Total Savings", "Remaining Balance"):
            label = ttk.Label(cards, style="Card.TLabel", padding=12)
            label.pack(side="left", expand=True, fill="x", padx=3)
            self.cards[name] = label
        ttk.Label(self, text="Recent Transactions").pack(anchor="w", pady=(10, 0))
        self.tree = self.table(("Date", "Type", "Details", "Amount"))

    def refresh(self):
        totals = self.manager.totals()
        keys = ("Allowance", "Expense", "Savings", "Balance")
        for (name, label), key in zip(self.cards.items(), keys):
            label.config(text=f"{name}\n{peso(totals[key])}")
        self.fill(self.tree, [(r.date, r.kind, r.get_details(), peso(r.amount))
                              for r in self.manager.records()[:10]])


class BudgetPage(BasePage):
    title = "Budget Planner"

    def build(self):
        form = self.row()
        self.period = self.field(form, "Period", ["Weekly", "Monthly"])
        self.amount = self.field(form, "Budget (₱)")
        self.button(form, "Set Budget", self.save)
        self.status = {}
        for period in ("Weekly", "Monthly"):
            label = ttk.Label(self)
            label.pack(anchor="w", pady=(20, 4))
            bar = ttk.Progressbar(self, length=500)
            bar.pack(anchor="w")
            self.status[period] = (label, bar)

    def save(self):
        self.run(lambda: self.manager.set_budget(self.period.get(), parse_money(self.amount.get())),
                 "Budget saved.")

    def refresh(self):
        for period, (label, bar) in self.status.items():
            limit, spent = self.manager.budget_status(period)
            if limit:
                left = limit - spent
                note = f"Remaining: {peso(left)}" if left >= 0 else f"OVER BUDGET by {peso(-left)}"
                label.config(text=f"{period}: spent {peso(spent)} of {peso(limit)}. {note}")
            else:
                label.config(text=f"{period}: no budget set. Spent {peso(spent)}")
            bar["value"] = min(100, spent * 100 / limit) if limit else 0


class SavingsPage(BasePage):
    title = "Savings Goals"

    def build(self):
        form = self.row()
        self.name = self.field(form, "Goal name")
        self.target = self.field(form, "Target (₱)")
        self.button(form, "Create Goal", self.create)
        self.tree = self.table(("ID", "Goal", "Target", "Saved", "Still Needed", "Progress"), 8)
        form = self.row()
        self.amount = self.field(form, "Amount (₱)")
        self.date = self.field(form, "Date", value=date.today().isoformat())
        self.button(form, "Add Money", lambda: self.move(1))
        self.button(form, "Withdraw", lambda: self.move(-1))
        self.button(form, "Delete Goal", self.delete)

    def create(self):
        if self.run(lambda: self.manager.add_goal(self.name.get(), parse_money(self.target.get())),
                    "Goal created."):
            self.name.delete(0, "end")
            self.target.delete(0, "end")

    def selected_goal(self):
        chosen = self.tree.selection()
        if not chosen:
            messagebox.showwarning("Select", "Select a goal in the table first.")
            return None
        return int(self.tree.item(chosen[0])["values"][0])

    def move(self, sign):
        """sign is 1 for a deposit and -1 for a withdrawal."""
        goal = self.selected_goal()
        if goal and self.run(lambda: self.manager.move_savings(
                goal, sign * parse_money(self.amount.get()), check_date(self.date.get())),
                "Savings updated."):
            self.amount.delete(0, "end")

    def delete(self):
        goal = self.selected_goal()
        if goal and messagebox.askyesno("Confirm", "Delete this goal and its savings history?"):
            self.run(lambda: self.manager.delete_goal(goal), "Goal deleted.")

    def refresh(self):
        chosen = self.tree.selection()
        keep = self.tree.item(chosen[0])["values"][0] if chosen else None
        rows = []
        for goal_id, goal in self.manager.goals().items():
            saved, target = self.manager.saved(goal_id), goal["target"]
            rows.append((goal_id, goal["name"], peso(target), peso(saved),
                         peso(max(0, target - saved)), f"{saved * 100 / target:.1f}%"))
        self.fill(self.tree, rows)
        for item in self.tree.get_children():       # keep the goal selected
            if self.tree.item(item)["values"][0] == keep:
                self.tree.selection_set(item)


class TransactionsPage(BasePage):
    title = "Transactions"

    def build(self):
        form = self.row()
        self.search = self.field(form, "Search")
        self.kind = self.field(form, "Type", ["All", "Allowance", "Expense", "Savings"])
        self.category = self.field(form, "Category", ["All"] + CATEGORIES)
        self.month = self.field(form, "Month (YYYY-MM)", value=date.today().strftime("%Y-%m"))
        self.button(form, "Apply", self.refresh)
        self.tree = self.table(("Date", "Type", "Details", "Amount"), 9)
        self.summary = ttk.Label(self, justify="left")
        self.summary.pack(anchor="w")

    def refresh(self):
        month = self.month.get().strip()
        if month:
            try:
                check_date(month + "-01")
            except ValueError:
                messagebox.showerror("Error", "Month must be YYYY-MM, or blank for all.")
                return
        text = self.search.get().strip().lower()
        rows = []
        for r in self.manager.records():
            line = (r.date, r.kind, r.get_details(), peso(r.amount))
            if (r.date.startswith(month)
                    and self.kind.get() in ("All", r.kind)
                    and self.category.get() in ("All", getattr(r, "category", None))
                    and text in " ".join(line).lower()):
                rows.append(line)
        self.fill(self.tree, rows)
        self.show_summary(month)

    def show_summary(self, month):
        """Monthly wrap-up (not affected by the other filters)."""
        totals = self.manager.totals(month)
        income = totals["Allowance"]
        percent = f"{totals['Savings'] * 100 / income:.1f}%" if income else "N/A"
        spending = {name: 0 for name in CATEGORIES}
        for r in self.manager.records():
            if r.kind == "Expense" and r.date.startswith(month):
                spending[r.category] += r.amount
        self.summary.config(text=(
            f"Summary for {month or 'all time'}\n"
            f"Allowance: {peso(income)}   Expenses: {peso(totals['Expense'])}   "
            f"Net savings: {peso(totals['Savings'])}   Savings rate: {percent}\n"
            + "   ".join(f"{name}: {peso(value)}" for name, value in spending.items())))
