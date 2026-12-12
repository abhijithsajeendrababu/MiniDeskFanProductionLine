"""Operator interface for the mini desk fan production line."""

import tkinter as tk
from tkinter import ttk

from production import ProductionLine
import sqlite3
from tkinter import messagebox
from cmms import MaintenanceDatabase, MaintenanceWindow
from database import ProductionDatabase


class FanHMI:
    STAGE_INTERVAL_MS = 800

    def __init__(self, root):
        self.root = root
        self.line = ProductionLine()
        self.database = ProductionDatabase()
        self.maintenance = MaintenanceDatabase()
        self.maintenance_window = None
        self.timer_id = None

        root.title("Mini Desk Fan Production Line — HMI")
        root.geometry("1050x720")
        root.minsize(850, 600)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.status = tk.StringVar(value="Idle")
        self.current_fan = tk.StringVar(value="—")
        self.completed = tk.StringVar(value="0")
        self.rejected = tk.StringVar(value="0")
        self.speed = tk.StringVar(value="—")
        self.temperature = tk.StringVar(value="—")
        self.vibration = tk.StringVar(value="—")

        self.build_interface()
        self.update_buttons()

    def build_interface(self):
        main = ttk.Frame(self.root, padding=20)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text="MINI DESK FAN PRODUCTION LINE",
            font=("Segoe UI", 20, "bold"),
        ).pack(pady=(0, 15))

        controls = ttk.Frame(main)
        controls.pack(fill="x")

        self.start_button = ttk.Button(
            controls, text="Start", command=self.start
        )
        self.start_button.pack(side="left", padx=(0, 8))

        self.stop_button = ttk.Button(
            controls, text="Stop", command=self.stop
        )
        self.stop_button.pack(side="left", padx=(0, 8))
        self.fault_button = ttk.Button(
            controls,
            text="Simulate conveyor jam",
            command=self.simulate_fault,
        )
        self.fault_button.pack(side="left", padx=(0, 8))

        ttk.Button(
            controls, text="Reset", command=self.reset
        ).pack(side="left")

        ttk.Label(
            controls, textvariable=self.status,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="right")

        ttk.Button(
            controls,
            text="Maintenance",
            command=self.open_maintenance,
        ).pack(side="left", padx=8)

        counters = ttk.Frame(main)
        counters.pack(fill="x", pady=15)

        self.add_card(counters, "Current fan", self.current_fan, 0)
        self.add_card(counters, "Completed fans", self.completed, 1)
        self.add_card(counters, "Rejected fans", self.rejected, 2)

        stages = ttk.LabelFrame(
            main, text="Production stages", padding=10
        )
        stages.pack(fill="x")

        self.stage_labels = []

        for index, name in enumerate(self.line.STAGES):
            label = tk.Label(
                stages,
                text=f"{index + 1}. {name}",
                bg="#e5e7eb",
                fg="#111827",
                padx=10,
                pady=10,
                anchor="w",
                font=("Segoe UI", 10),
            )
            label.grid(
                row=index // 3,
                column=index % 3,
                sticky="nsew",
                padx=4,
                pady=4,
            )
            self.stage_labels.append(label)

        for column in range(3):
            stages.columnconfigure(column, weight=1)

        readings = ttk.LabelFrame(
            main,
            text="Latest quality inspection — simulated readings",
            padding=10,
        )
        readings.pack(fill="x", pady=15)

        self.add_card(readings, "Motor speed", self.speed, 0)
        self.add_card(readings, "Temperature", self.temperature, 1)
        self.add_card(readings, "Vibration", self.vibration, 2)

        log_frame = ttk.LabelFrame(
            main, text="Production log", padding=8
        )
        log_frame.pack(fill="both", expand=True)

        columns = ("fan", "stage", "result", "reason")

        self.log = ttk.Treeview(
            log_frame,
            columns=columns,
            show="headings",
            height=9,
        )

        headings = {
            "fan": "Fan",
            "stage": "Stage",
            "result": "Result",
            "reason": "Defect reason",
        }

        for column, heading in headings.items():
            self.log.heading(column, text=heading)

        self.log.column("fan", width=65, stretch=False)
        self.log.column("stage", width=250)
        self.log.column("result", width=110, stretch=False)
        self.log.column("reason", width=300)

        scrollbar = ttk.Scrollbar(
            log_frame,
            orient="vertical",
            command=self.log.yview,
        )
        self.log.configure(yscrollcommand=scrollbar.set)

        self.log.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.log.tag_configure("rejected", foreground="#b91c1c")
        self.log.tag_configure("completed", foreground="#15803d")

    @staticmethod
    def add_card(parent, title, variable, column):
        parent.columnconfigure(column, weight=1)

        card = ttk.LabelFrame(parent, text=title, padding=12)
        card.grid(
            row=0, column=column,
            sticky="nsew", padx=5,
        )

        ttk.Label(
            card,
            textvariable=variable,
            font=("Segoe UI", 19, "bold"),
        ).pack()

    def update_buttons(self):
        can_start = (
            not self.line.running
            and not self.line.fault_reason
        )

        self.start_button.configure(
            state="normal" if can_start else "disabled"
        )
        self.stop_button.configure(
            state="normal" if self.line.running else "disabled"
        )
        self.fault_button.configure(
            state="normal" if self.line.running else "disabled"
        )

    def start(self):
        if self.line.running or self.line.fault_reason:
            return

        self.line.start()
        self.status.set("Running")
        self.update_buttons()
        self.process_stage()

    def cancel_timer(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def stop(self):
        self.cancel_timer()
        self.line.stop()
        self.status.set("Paused")
        self.update_buttons()

    def simulate_fault(self):
        if not self.line.running:
            return

        self.cancel_timer()
        self.line.trigger_fault()
        self.status.set(
            f"FAULT: {self.line.fault_reason} — press Reset"
        )

        # Highlight the most recently processed stage.
        if self.line.current_fan is not None:
            stage = max(0, self.line.current_fan.stage - 1)
            self.stage_labels[stage].configure(
                bg="#b91c1c",
                fg="white",
            )

        self.log.insert(
            "",
            "end",
            values=(
                "Machine",
                "Conveyor",
                "Fault",
                self.line.fault_reason,
            ),
            tags=("rejected",),
        )
        self.log.yview_moveto(1.0)
        self.update_buttons()
        try:
            self.maintenance.create_record(
                "Conveyor", self.line.fault_reason
            )
            if (
                self.maintenance_window is not None
                and self.maintenance_window.winfo_exists()
            ):
                self.maintenance_window.refresh()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Maintenance record not saved",
                str(error),
                parent=self.root,
            )

        self.database.record_fault(self.line)
        
    def reset(self):
        self.cancel_timer()
        self.line.reset()

        self.status.set("Idle")
        self.current_fan.set("—")
        self.completed.set("0")
        self.rejected.set("0")
        self.speed.set("—")
        self.temperature.set("—")
        self.vibration.set("—")

        for item in self.log.get_children():
            self.log.delete(item)

        for label in self.stage_labels:
            label.configure(bg="#e5e7eb", fg="#111827")

        self.update_buttons()

    def process_stage(self):
        self.timer_id = None

        if not self.line.running:
            return

        event = self.line.step()
        self.database.record(event, self.line)

        self.current_fan.set(f"#{event['fan_id']}")
        self.completed.set(str(self.line.completed))
        self.rejected.set(str(self.line.rejected))

        stage_index = self.line.STAGES.index(event["stage"])

        for index, label in enumerate(self.stage_labels):
            active = index == stage_index
            label.configure(
                bg="#2563eb" if active else "#e5e7eb",
                fg="white" if active else "#111827",
            )

        if event["status"] == "rejected":
            self.stage_labels[stage_index].configure(bg="#b91c1c")
        elif event["status"] == "completed":
            self.stage_labels[stage_index].configure(bg="#15803d")

        if event["motor_speed_rpm"] is not None:
            self.speed.set(f"{event['motor_speed_rpm']:.0f} rpm")
            self.temperature.set(f"{event['temperature_c']:.1f} °C")
            self.vibration.set(f"{event['vibration_mm_s']:.2f} mm/s")

        result = {
            "in_progress": "Stage passed",
            "completed": "Completed",
            "rejected": "Rejected",
        }[event["status"]]

        item = self.log.insert(
            "",
            "end",
            values=(
                f"#{event['fan_id']}",
                event["stage"],
                result,
                event["reason"],
            ),
            tags=(event["status"],),
        )
        self.log.see(item)

        # Keep the visible log manageable during longer runs.
        rows = self.log.get_children()
        if len(rows) > 500:
            self.log.delete(rows[0])

        self.timer_id = self.root.after(
            self.STAGE_INTERVAL_MS,
            self.process_stage,
        )

    def open_maintenance(self):
        if (
            self.maintenance_window is not None
            and self.maintenance_window.winfo_exists()
        ):
            self.maintenance_window.lift()
            return

        self.maintenance_window = MaintenanceWindow(
            self.root, self.maintenance
        )

    def close(self):
        self.cancel_timer()
        self.line.stop()
        self.database.close()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = FanHMI(window)
    window.mainloop()