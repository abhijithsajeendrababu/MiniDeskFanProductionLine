"""Maintenance records and their Tkinter viewer."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog


class MaintenanceDatabase:
    def __init__(self):
        self.path = Path(__file__).with_name("cmms.db")

        with self.connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS maintenance_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    machine TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Open',
                    completed_at TEXT,
                    notes TEXT NOT NULL DEFAULT ''
                )
            """)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=3)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def timestamp():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def create_record(self, machine, reason):
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO maintenance_records
                    (created_at, machine, reason)
                VALUES (?, ?, ?)
                """,
                (self.timestamp(), machine, reason),
            )
            return cursor.lastrowid

    def list_records(self):
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT * FROM maintenance_records
                ORDER BY id DESC
                """
            ).fetchall()

    def complete_record(self, record_id, notes):
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE maintenance_records
                SET status = 'Completed', completed_at = ?, notes = ?
                WHERE id = ? AND status = 'Open'
                """,
                (self.timestamp(), notes, record_id),
            )


class MaintenanceWindow(tk.Toplevel):
    def __init__(self, parent, database):
        super().__init__(parent)
        self.database = database
        self.title("Mini Desk Fan - Maintenance Records")
        self.geometry("1100x450")
        self.minsize(750, 300)

        main = ttk.Frame(self, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text="Maintenance records - timestamps in UTC",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        table_area = ttk.Frame(main)
        table_area.pack(fill="both", expand=True)
        table_area.rowconfigure(0, weight=1)
        table_area.columnconfigure(0, weight=1)

        columns = (
            "id", "created", "machine", "reason",
            "status", "completed", "notes",
        )
        self.table = ttk.Treeview(
            table_area, columns=columns, show="headings",
            selectmode="browse",
        )
        titles = (
            "ID", "Created (UTC)", "Machine", "Reason",
            "Status", "Completed (UTC)", "Repair notes",
        )
        widths = (50, 180, 90, 130, 100, 180, 220)

        for column, title, width in zip(columns, titles, widths):
            self.table.heading(column, text=title)
            self.table.column(column, width=width, minwidth=40)

        self.table.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(
            table_area, orient="vertical", command=self.table.yview
        )
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(
            table_area, orient="horizontal", command=self.table.xview
        )
        horizontal.grid(row=1, column=0, sticky="ew")
        self.table.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set,
        )

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=(10, 0))
        ttk.Button(
            controls, text="Refresh", command=self.refresh
        ).pack(side="left")
        ttk.Button(
            controls, text="Complete selected record",
            command=self.complete_selected,
        ).pack(side="left", padx=8)
        ttk.Button(
            controls, text="Close", command=self.destroy
        ).pack(side="right")
        self.refresh()

    def refresh(self):
        try:
            records = self.database.list_records()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Maintenance database", str(error), parent=self
            )
            return

        for item in self.table.get_children():
            self.table.delete(item)
        for record in records:
            self.table.insert(
                "", "end", iid=str(record["id"]),
                values=(
                    record["id"], record["created_at"],
                    record["machine"], record["reason"],
                    record["status"], record["completed_at"] or "",
                    record["notes"],
                ),
            )

    def complete_selected(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo(
                "Maintenance", "Select a record first.", parent=self
            )
            return

        values = self.table.item(selected[0], "values")
        if values[4] == "Completed":
            messagebox.showinfo(
                "Maintenance", "This record is already completed.",
                parent=self,
            )
            return

        notes = simpledialog.askstring(
            "Repair notes",
            "Describe the simulated maintenance performed:",
            parent=self,
        )
        if notes is None:
            return
        if not notes.strip():
            messagebox.showwarning(
                "Maintenance", "Please enter repair notes.", parent=self
            )
            return

        try:
            self.database.complete_record(int(selected[0]), notes.strip())
        except sqlite3.Error as error:
            messagebox.showerror(
                "Maintenance database", str(error), parent=self
            )
            return
        self.refresh()
