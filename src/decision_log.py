"""Tiny audit-trail helper: every data decision is recorded with what / why / how many."""
import pandas as pd


class DecisionLog:
    def __init__(self):
        self.rows = []

    def add(self, step, issue, action, reason, rows_affected="n/a"):
        self.rows.append({"id": len(self.rows) + 1, "step": step, "issue": issue,
                          "action": action, "reason": reason, "rows_affected": rows_affected})

    def to_frame(self):
        return pd.DataFrame(self.rows)

    def save(self, path):
        self.to_frame().to_csv(path, index=False)
