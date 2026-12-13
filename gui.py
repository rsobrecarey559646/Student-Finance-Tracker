"""Base page and the Allowance / Expense screens."""
import sqlite3
import tkinter as tk
from abc import ABC, abstractmethod
from datetime import date
from tkinter import ttk, messagebox
from finance import SOURCES, CATEGORIES, parse_money, check_date, peso
from models import Allowance, Expense


class BasePage(ttk.Frame, ABC):
    """Abstract page: every screen must define refresh()."""
    title = ""

    def __init__(self, parent, manager):
        super().__init__(parent, padding=20)
        self.manager = manager
        ttk.Label(self, text=self.title, style="Title.TLabel").pack(anchor="w", pady=(0, 10))
        self.build()

    @abstractmethod
    def build(self):
        """Create the widgets."""

    @abstractmethod
    def refresh(self):
        """Reload data from the database."""

    def row(self):
        frame = ttk.Frame(self)
        frame.pack(fill="x", pady=4)
        return frame

    def field(self, parent, label, choices=None, value=""):
        """A labelled text box, or a dropdown if choices are given."""
        box = ttk.Frame(parent)
        box.pack(side="left", padx=(0, 10))
        ttk.Label(box, text=label).pack(anchor="w")
        if choices is None:
            widget = ttk.Entry(box, width=18)
            widget.insert(0, value)
        else:
            widget = ttk.Combobox(box, values=choices, state="readonly", width=17)
            widget.set(value or (choices[0] if choices else ""))
        widget.pack()
        return widget

    def button(self, parent, text, command):
        ttk.Button(parent, text=text, command=command).pack(side="left", padx=(0, 6), anchor="s")

    def table(self, columns, height=10):
        tree = ttk.Treeview(self, columns=columns, show="headings", height=height)
        for name in columns:
            tree.heading(name, text=name)
            tree.column(name, width=130)
        tree.pack(fill="both", expand=True, pady=8)
        return tree

    def fill(self, tree, rows):
        tree.delete(*tree.get_children())
        for values in rows:
            tree.insert("", "end", values=values)

    def run(self, action, success):
        """Run an action and show a success or error message."""
        try:
            action()
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Error", str(error))
            return False
        self.refresh()
        messagebox.showinfo("Success", success)
        return True


class RecordPage(BasePage):
    """Shared form and table for adding, editing and deleting records."""
    kind = ""

    def build(self):
        self.form = self.row()
        self.amount = self.field(self.form, "Amount (₱)")
        self.date = self.field(self.form, "Date (YYYY-MM-DD)", value=date.today().isoformat())
        self.build_extra()
        buttons = self.row()
        self.button(buttons, "Add", self.add)
        self.button(buttons, "Update", self.update_record)
        self.button(buttons, "Delete", self.delete)
        self.button(buttons, "Clear", self.clear)
        self.tree = self.table(("ID", "Date", "Details", "Amount"))
        self.tree.bind("<<TreeviewSelect>>", self.select)

    @abstractmethod
    def build_extra(self):
        """Extra input fields."""

    @abstractmethod
    def make_record(self, record_id):
        """Create a record object from the form."""

    @abstractmethod
    def show_extra(self, record):
        """Copy a selected record into the extra fields."""

    def refresh(self):
        self.items = {r.record_id: r for r in self.manager.records() if r.kind == self.kind}
        self.fill(self.tree, [(r.record_id, r.date, r.get_details(), peso(r.amount))
                              for r in self.items.values()])

    def selected_id(self):
        chosen = self.tree.selection()
        return int(self.tree.item(chosen[0])["values"][0]) if chosen else None

    def set_text(self, entry, text):
        entry.delete(0, "end")
        entry.insert(0, text)

    def select(self, event):
        if self.selected_id() is not None:
            record = self.items[self.selected_id()]
            self.set_text(self.amount, f"{record.amount / 100:.2f}")
            self.set_text(self.date, record.date)
            self.show_extra(record)

    def clear(self):
        self.tree.selection_set()
        self.set_text(self.amount, "")
        self.set_text(self.date, date.today().isoformat())

    def save(self, record_id, message):
        if self.run(lambda: self.manager.save(self.make_record(record_id)), message):
            self.clear()

    def add(self):
        self.save(None, "Record added.")

    def update_record(self):
        if self.selected_id() is None:
            messagebox.showwarning("Select", "Select a record first.")
        else:
            self.save(self.selected_id(), "Record updated.")

    def delete(self):
        record_id = self.selected_id()
        if record_id is None:
            messagebox.showwarning("Select", "Select a record first.")
        elif messagebox.askyesno("Confirm", "Delete this record?"):
            if self.run(lambda: self.manager.delete(self.kind, record_id), "Record deleted."):
                self.clear()


class AllowancePage(RecordPage):
    title, kind = "Allowance", "Allowance"

    def build_extra(self):
        self.source = self.field(self.form, "Source", SOURCES)

    def make_record(self, record_id):
        return Allowance(parse_money(self.amount.get()), check_date(self.date.get()),
                         self.source.get(), record_id)

    def show_extra(self, record):
        self.source.set(record.source)


class ExpensePage(RecordPage):
    title, kind = "Expenses", "Expense"

    def build_extra(self):
        self.description = self.field(self.form, "Description")
        self.category = self.field(self.form, "Category", CATEGORIES)

    def make_record(self, record_id):
        text = self.description.get().strip()
        if not text:
            raise ValueError("Enter a description.")
        return Expense(parse_money(self.amount.get()), check_date(self.date.get()),
                       text, self.category.get(), record_id)

    def show_extra(self, record):
        self.set_text(self.description, record.description)
        self.category.set(record.category)
