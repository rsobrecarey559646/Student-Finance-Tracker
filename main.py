"""Run this file to start the Student Finance Tracker."""
import tkinter as tk
from tkinter import ttk
from database import DatabaseManager
from finance import FinanceManager
from gui import AllowancePage, ExpensePage
from pages import DashboardPage, BudgetPage, SavingsPage, TransactionsPage


class App(tk.Tk):
    """Main window with a sidebar."""

    def __init__(self, manager):
        super().__init__()
        self.title("Student Finance Tracker")
        self.geometry("1050x620")
        self.set_style()
        sidebar = tk.Frame(self, bg="#1f3a5f", width=170)
        sidebar.pack(side="left", fill="y")
        content = ttk.Frame(self)
        content.pack(side="right", fill="both", expand=True)
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        self.pages = []
        for page_class in (DashboardPage, AllowancePage, ExpensePage,
                           BudgetPage, SavingsPage, TransactionsPage):
            page = page_class(content, manager)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages.append(page)
            tk.Button(sidebar, text=page.title, bg="#1f3a5f", fg="white", relief="flat",
                      width=18, pady=10, command=lambda p=page: self.show(p)).pack()
        self.show(self.pages[0])

    def set_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Title.TLabel", font=("Arial", 18, "bold"), foreground="#1f3a5f")
        style.configure("Card.TLabel", background="#e6eef8", font=("Arial", 12, "bold"))

    def show(self, page):
        page.refresh()          # same call, different behavior per page
        page.tkraise()


if __name__ == "__main__":
    App(FinanceManager(DatabaseManager())).mainloop()
