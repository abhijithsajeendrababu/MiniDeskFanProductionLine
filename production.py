"""Mini desk fan production line simulation."""

from dataclasses import dataclass
import random
import time


@dataclass
class Fan:
    number: int
    stage: int = 0
    motor_speed: float = 0.0
    temperature: float = 0.0
    vibration: float = 0.0


class ProductionLine:
    STAGES = (
        "Assemble base and stand",
        "Install motor",
        "Fit blades and protective guard",
        "Connect switch and power cable",
        "Quality inspection",
        "Package fan",
    )

    # Simulated chance of a defect at each assembly stage.
    ASSEMBLY_DEFECTS = {
        0: (0.03, "Loose stand"),
        1: (0.03, "Motor incorrectly mounted"),
        2: (0.04, "Blades or guard incorrectly fitted"),
        3: (0.03, "Faulty electrical connection"),
    }

    def __init__(self, seed=None):
        self.random = random.Random(seed)
        self.reset()

    def reset(self):
        """Clear production progress and counters."""
        self.running = False
        self.fault_reason = ""
        self.current_fan = None
        self.started = 0
        self.completed = 0
        self.rejected = 0
        self.history = []

    def start(self):
        """Start production only when no machine fault is active."""
        if self.fault_reason:
            return

        self.running = True

    def stop(self):
        """Pause production, keeping the current fan."""
        self.running = False

    def trigger_fault(self):
        """Simulate a conveyor jam while production is running."""
        if not self.running:
            return

        self.fault_reason = "Conveyor jam"
        self.running = False

    def step(self):
        """Process one stage and return its result."""
        if not self.running:
            return None

        if self.current_fan is None:
            self.started += 1
            self.current_fan = Fan(number=self.started)

        fan = self.current_fan
        stage_number = fan.stage
        stage_name = self.STAGES[stage_number]
        reason = ""
        status = "in_progress"

        if stage_number in self.ASSEMBLY_DEFECTS:
            probability, defect = self.ASSEMBLY_DEFECTS[stage_number]

            if self.random.random() < probability:
                reason = defect

        elif stage_number == 4:
            # Synthetic test readings, not real sensor measurements.
            fan.motor_speed = round(self.random.gauss(2000, 150), 1)
            fan.temperature = round(self.random.gauss(38, 4), 1)
            fan.vibration = round(
                max(0.0, self.random.gauss(1.0, 0.4)), 2
            )

            defects = []

            if not 1700 <= fan.motor_speed <= 2300:
                defects.append("Motor speed outside allowed range")

            if not 0 <= fan.temperature <= 50:
                defects.append("Temperature outside allowed range")

            if fan.vibration > 1.8:
                defects.append("Excessive vibration")

            reason = "; ".join(defects)

        if reason:
            status = "rejected"
            self.rejected += 1

        elif stage_number == len(self.STAGES) - 1:
            status = "completed"
            self.completed += 1

        event = {
            "timestamp": time.time(),
            "fan_id": fan.number,
            "stage": stage_name,
            "status": status,
            "reason": reason,
            # Readings become available at quality inspection.
            "motor_speed_rpm": (
                fan.motor_speed if stage_number >= 4 else None
            ),
            "temperature_c": (
                fan.temperature if stage_number >= 4 else None
            ),
            "vibration_mm_s": (
                fan.vibration if stage_number >= 4 else None
            ),
        }

        self.history.append(event)

        if status in ("rejected", "completed"):
            self.current_fan = None
        else:
            fan.stage += 1

        return event


def main():
    """Run a demonstration with ten fans."""
    line = ProductionLine(seed=42)
    line.start()

    print("MINI DESK FAN PRODUCTION LINE")
    print("Press Ctrl+C to stop.\n")

    try:
        while line.completed + line.rejected < 10:
            event = line.step()

            print(
                f"Fan #{event['fan_id']:02d} | "
                f"{event['stage']} | {event['status']}"
            )

            if event["reason"]:
                print(f"  Reason: {event['reason']}")

            if event["motor_speed_rpm"] is not None:
                print(
                    f"  Speed: {event['motor_speed_rpm']} rpm | "
                    f"Temperature: {event['temperature_c']} °C | "
                    f"Vibration: {event['vibration_mm_s']} mm/s"
                )

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nProduction interrupted.")

    finally:
        line.stop()
        print(
            f"\nCompleted: {line.completed} | "
            f"Rejected: {line.rejected}"
        )


if __name__ == "__main__":
    main()