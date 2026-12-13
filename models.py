"""Record classes. All money is stored as whole centavos."""
from abc import ABC, abstractmethod


class Record(ABC):
    """Abstract parent of every money transaction (abstraction)."""
    kind = ""

    def __init__(self, amount, date, record_id=None):
        self.amount = amount          # goes through the property below
        self.date = date
        self.record_id = record_id

    @property
    def amount(self):
        return self._amount           # protected value (encapsulation)

    @amount.setter
    def amount(self, value):
        self._check_amount(value)
        self._amount = value

    def _check_amount(self, value):
        if value <= 0:
            raise ValueError("Amount must be greater than zero.")

    @abstractmethod
    def balance_effect(self):
        """How this record changes the money on hand."""

    @abstractmethod
    def get_details(self):
        """Short description shown in tables."""


class Allowance(Record):            # inheritance
    kind = "Allowance"

    def __init__(self, amount, date, source, record_id=None):
        super().__init__(amount, date, record_id)
        self.source = source

    def balance_effect(self):       # polymorphism: money comes in
        return self.amount

    def get_details(self):
        return self.source


class Expense(Record):
    kind = "Expense"

    def __init__(self, amount, date, description, category, record_id=None):
        super().__init__(amount, date, record_id)
        self.description = description
        self.category = category

    def balance_effect(self):       # money goes out
        return -self.amount

    def get_details(self):
        return f"{self.category}: {self.description}"


class SavingsEntry(Record):
    """Positive amount = deposit, negative amount = withdrawal."""
    kind = "Savings"

    def __init__(self, amount, date, goal_id, goal_name, record_id=None):
        super().__init__(amount, date, record_id)
        self.goal_id = goal_id
        self.goal_name = goal_name

    def _check_amount(self, value):  # overrides the parent rule
        if value == 0:
            raise ValueError("Amount cannot be zero.")

    def balance_effect(self):
        return -self.amount

    def get_details(self):
        action = "Deposit to" if self.amount > 0 else "Withdrawal from"
        return f"{action} {self.goal_name}"
