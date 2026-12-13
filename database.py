
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS allowances(id INTEGER PRIMARY KEY, amount INTEGER, date TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY, amount INTEGER, date TEXT,
    description TEXT, category TEXT);
CREATE TABLE IF NOT EXISTS savings_goals(id INTEGER PRIMARY KEY, name TEXT, target INTEGER);
CREATE TABLE IF NOT EXISTS savings_entries(id INTEGER PRIMARY KEY,
    goal_id INTEGER REFERENCES savings_goals(id), amount INTEGER, date TEXT);
CREATE TABLE IF NOT EXISTS budgets(period TEXT PRIMARY KEY, amount INTEGER);
"""


class DatabaseManager:
    """Create, read, update and delete rows. Table names come only from our code."""

    def __init__(self, path=Path(__file__).with_name("finance.db")):
        self.__connection = sqlite3.connect(path)   # private (encapsulation)
        self.__connection.row_factory = sqlite3.Row
        self.__connection.executescript(SCHEMA)

    def __run(self, sql, values=()):
        with self.__connection:                     # saves, or undoes on error
            return self.__connection.execute(sql, values)

    def insert(self, table, data):
        columns = ", ".join(data)
        marks = ", ".join("?" for _ in data)
        self.__run(f"INSERT OR REPLACE INTO {table}({columns}) VALUES({marks})", list(data.values()))

    def select(self, table):
        return self.__run(f"SELECT * FROM {table}").fetchall()

    def update(self, table, row_id, data):
        changes = ", ".join(f"{column}=?" for column in data)
        self.__run(f"UPDATE {table} SET {changes} WHERE id=?", [*data.values(), row_id])

    def delete(self, table, value, column="id"):
        self.__run(f"DELETE FROM {table} WHERE {column}=?", (value,))
