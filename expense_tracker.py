"""
Expense Tracker
---------------
A command-line personal finance tracker using:
  - Object-Oriented Programming (dataclasses, enums)
  - CSV file persistence
  - Data analysis (totals, averages, category breakdowns)
  - Input validation & error handling
  - Type hints throughout

Usage:
    python expense_tracker.py
"""

import csv
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional


class Category(Enum):
    FOOD        = "Food"
    TRANSPORT   = "Transport"
    HOUSING     = "Housing"
    HEALTH      = "Health"
    SHOPPING    = "Shopping"
    EDUCATION   = "Education"
    ENTERTAINMENT = "Entertainment"
    OTHER       = "Other"

    @classmethod
    def from_string(cls, s: str) -> "Category":
        for member in cls:
            if member.value.lower() == s.strip().lower():
                return member
        raise ValueError(f"Unknown category: '{s}'")

    @classmethod
    def menu_string(cls) -> str:
        return "\n".join(f"  {i+1}. {c.value}" for i, c in enumerate(cls))


@dataclass
class Expense:
    id: int
    amount: float
    category: Category
    description: str
    date: datetime = field(default_factory=datetime.now)

    def to_csv_row(self) -> list:
        return [
            self.id,
            f"{self.amount:.2f}",
            self.category.value,
            self.description,
            self.date.strftime("%Y-%m-%d %H:%M"),
        ]

    @classmethod
    def from_csv_row(cls, row: list) -> "Expense":
        return cls(
            id=int(row[0]),
            amount=float(row[1]),
            category=Category.from_string(row[2]),
            description=row[3],
            date=datetime.strptime(row[4], "%Y-%m-%d %H:%M"),
        )




class ExpenseRepository:
    CSV_HEADER = ["id", "amount", "category", "description", "date"]

    def __init__(self, filepath: str = "expenses.csv"):
        self.filepath = Path(filepath)
        self._ensure_file()

    def _ensure_file(self) -> None:
        if not self.filepath.exists():
            with open(self.filepath, "w", newline="") as f:
                csv.writer(f).writerow(self.CSV_HEADER)

    def load_all(self) -> list[Expense]:
        expenses: list[Expense] = []
        with open(self.filepath, newline="") as f:
            reader = csv.reader(f)
            next(reader)  # skip header
            for row in reader:
                if row:
                    try:
                        expenses.append(Expense.from_csv_row(row))
                    except (ValueError, IndexError):
                        pass  # skip corrupted rows
        return expenses

    def save_all(self, expenses: list[Expense]) -> None:
        with open(self.filepath, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(self.CSV_HEADER)
            for e in expenses:
                writer.writerow(e.to_csv_row())

    def next_id(self, expenses: list[Expense]) -> int:
        return max((e.id for e in expenses), default=0) + 1


def total(expenses: list[Expense]) -> float:
    return sum(e.amount for e in expenses)

def average(expenses: list[Expense]) -> float:
    return total(expenses) / len(expenses) if expenses else 0.0

def by_category(expenses: list[Expense]) -> dict[Category, float]:
    result: dict[Category, float] = {}
    for e in expenses:
        result[e.category] = result.get(e.category, 0.0) + e.amount
    return dict(sorted(result.items(), key=lambda x: x[1], reverse=True))

def filter_by_month(expenses: list[Expense], year: int, month: int) -> list[Expense]:
    return [e for e in expenses if e.date.year == year and e.date.month == month]

def top_expenses(expenses: list[Expense], n: int = 5) -> list[Expense]:
    return sorted(expenses, key=lambda e: e.amount, reverse=True)[:n]



LINE  = "─" * 50
DLINE = "═" * 50

def clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")

def header(title: str) -> None:
    print(f"\n{DLINE}")
    print(f"  💰  {title.upper()}")
    print(DLINE)

def prompt(msg: str) -> str:
    return input(f"  {msg} ").strip()

def success(msg: str) -> None:
    print(f"\n  ✅  {msg}")

def error(msg: str) -> None:
    print(f"\n  ❌  {msg}")

def ask_amount() -> Optional[float]:
    raw = prompt("Amount (₹): ")
    try:
        val = float(raw)
        if val <= 0:
            raise ValueError
        return round(val, 2)
    except ValueError:
        error("Amount must be a positive number.")
        return None

def ask_category() -> Optional[Category]:
    print(f"\n  Categories:\n{Category.menu_string()}")
    raw = prompt("Pick a number:")
    cats = list(Category)
    try:
        idx = int(raw) - 1
        if not (0 <= idx < len(cats)):
            raise ValueError
        return cats[idx]
    except ValueError:
        error("Invalid choice.")
        return None

def fmt_money(amount: float) -> str:
    return f"₹{amount:,.2f}"

def bar(amount: float, max_amount: float, width: int = 20) -> str:
    filled = int((amount / max_amount) * width) if max_amount else 0
    return "█" * filled + "░" * (width - filled)




class ExpenseTracker:
    def __init__(self):
        self.repo = ExpenseRepository()
        self.expenses: list[Expense] = self.repo.load_all()

    def _save(self) -> None:
        self.repo.save_all(self.expenses)

    
    def add_expense(self) -> None:
        header("Add Expense")
        amount = ask_amount()
        if amount is None:
            return
        category = ask_category()
        if category is None:
            return
        description = prompt("Description:") or "No description"

        expense = Expense(
            id=self.repo.next_id(self.expenses),
            amount=amount,
            category=category,
            description=description,
        )
        self.expenses.append(expense)
        self._save()
        success(f"Added {fmt_money(amount)} under {category.value}.")

    def view_all(self) -> None:
        header("All Expenses")
        if not self.expenses:
            print("\n  No expenses recorded yet.")
            return

        print(f"\n  {'#':<5} {'Date':<13} {'Category':<15} {'Amount':>10}  Description")
        print(f"  {LINE}")
        for e in sorted(self.expenses, key=lambda x: x.date, reverse=True):
            date_str = e.date.strftime("%d %b %Y")
            desc = e.description[:28] + "…" if len(e.description) > 29 else e.description
            print(f"  {e.id:<5} {date_str:<13} {e.category.value:<15} {fmt_money(e.amount):>10}  {desc}")

        print(f"  {LINE}")
        print(f"  {'TOTAL':<34} {fmt_money(total(self.expenses)):>10}")
        print(f"  {'AVERAGE':<34} {fmt_money(average(self.expenses)):>10}")

    def view_summary(self) -> None:
        header("Summary by Category")
        if not self.expenses:
            print("\n  No data yet.")
            return

        breakdown = by_category(self.expenses)
        grand = total(self.expenses)
        max_val = max(breakdown.values(), default=1)

        print()
        for cat, amt in breakdown.items():
            pct = (amt / grand * 100) if grand else 0
            b   = bar(amt, max_val)
            print(f"  {cat.value:<15} {b} {fmt_money(amt):>10}  ({pct:.1f}%)")

        print(f"\n  {LINE}")
        print(f"  Grand Total: {fmt_money(grand)}")
        print(f"  Avg/expense: {fmt_money(average(self.expenses))}")
        print(f"  # Expenses:  {len(self.expenses)}")

    def view_monthly(self) -> None:
        header("Monthly Report")
        now = datetime.now()
        year_raw  = prompt(f"Year  [{now.year}]:") or str(now.year)
        month_raw = prompt(f"Month [{now.month}]:") or str(now.month)
        try:
            year, month = int(year_raw), int(month_raw)
            if not (1 <= month <= 12):
                raise ValueError
        except ValueError:
            error("Invalid year or month.")
            return

        filtered = filter_by_month(self.expenses, year, month)
        month_name = datetime(year, month, 1).strftime("%B %Y")
        print(f"\n  Report for: {month_name}")
        print(f"  {LINE}")

        if not filtered:
            print("  No expenses this month.")
            return

        breakdown = by_category(filtered)
        for cat, amt in breakdown.items():
            print(f"  {cat.value:<20} {fmt_money(amt):>10}")

        print(f"  {LINE}")
        print(f"  Total: {fmt_money(total(filtered))}")

        print(f"\n  Top {min(5, len(filtered))} expenses:")
        for e in top_expenses(filtered):
            print(f"    • {e.description[:30]:<30} {fmt_money(e.amount)}")

    def delete_expense(self) -> None:
        header("Delete Expense")
        self.view_all()
        if not self.expenses:
            return
        raw = prompt("\nEnter expense ID to delete (or 0 to cancel):")
        try:
            eid = int(raw)
            if eid == 0:
                return
            before = len(self.expenses)
            self.expenses = [e for e in self.expenses if e.id != eid]
            if len(self.expenses) < before:
                self._save()
                success(f"Expense #{eid} deleted.")
            else:
                error(f"No expense with ID {eid}.")
        except ValueError:
            error("Please enter a valid number.")

    

    def run(self) -> None:
        menu = {
            "1": ("Add expense",        self.add_expense),
            "2": ("View all expenses",  self.view_all),
            "3": ("Summary by category",self.view_summary),
            "4": ("Monthly report",     self.view_monthly),
            "5": ("Delete an expense",  self.delete_expense),
            "6": ("Quit",               None),
        }

        while True:
            header("Expense Tracker")
            print(f"\n  Loaded {len(self.expenses)} expense(s).")
            print(f"  Total spent: {fmt_money(total(self.expenses))}\n")
            for key, (label, _) in menu.items():
                print(f"  {key}. {label}")

            choice = prompt("\nChoose an option:")
            if choice not in menu:
                error("Invalid option.")
                input("\n  Press Enter to continue...")
                continue

            label, action = menu[choice]
            if action is None:
                print("\n Goodbye!\n")
                sys.exit(0)

            action()
            input("\n  Press Enter to continue...")




if __name__ == "__main__":
    try:
        ExpenseTracker().run()
    except KeyboardInterrupt:
        print("\n\n Goodbye!\n")
        sys.exit(0)
