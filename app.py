

from __future__ import annotations

import platform
import tkinter as tk
from dataclasses import dataclass
from time import monotonic

try:
    import psutil
except ImportError as exc:  # pragma: no cover - startup guidance
    raise SystemExit("Missing dependency. Run: py -m pip install -r requirements.txt") from exc


REFRESH_MS = 1_000
PANEL_WIDTH = 260
PANEL_HEIGHT = 220
PADDING = 14
BACKGROUND = "#10151d"
ACCENT = "#58d6ff"
TEXT = "#e8f1f5"
MUTED = "#99aab5"


@dataclass
class NetworkCounter:
    sent: int
    received: int
    timestamp: float


class HardwareOverlay:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Hardware Monitor")
        self.root.geometry(f"{PANEL_WIDTH}x{PANEL_HEIGHT}+30+60")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)  # compact overlay without a title bar
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.82)  # transparent panel, readable text
        self.root.configure(bg=BACKGROUND)

        self.canvas = tk.Canvas(
            self.root,
            width=PANEL_WIDTH,
            height=PANEL_HEIGHT,
            bg=BACKGROUND,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_rectangle(
            1, 1, PANEL_WIDTH - 2, PANEL_HEIGHT - 2,
            outline="#5a7180", width=1,
        )

        self.title_id = self.canvas.create_text(
            PADDING, PADDING, anchor="nw", fill=ACCENT,
            font=("Segoe UI Semibold", 11), text="HARDWARE MONITOR",
        )
        self.stats_id = self.canvas.create_text(
            PADDING, PADDING + 30, anchor="nw", fill=TEXT,
            font=("Cascadia Mono", 10), justify="left", text="Loading…",
        )
        self.hint_id = self.canvas.create_text(
            PADDING, PANEL_HEIGHT - 18, anchor="nw", fill=MUTED,
            font=("Segoe UI", 8), text="Drag to move • Right-click to close",
        )

        self.drag_x = 0
        self.drag_y = 0
        self.network: NetworkCounter | None = None
        self.disk_label = self._disk_label()

        self.canvas.bind("<ButtonPress-1>", self._start_drag)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<Button-3>", lambda _event: self.root.destroy())
        self.root.bind("<Control-q>", lambda _event: self.root.destroy())
        self.root.bind("<Escape>", lambda _event: self.root.destroy())

        # Prime psutil's percentage intervals before the first visible update.
        psutil.cpu_percent(interval=None, percpu=True)
        self._update()

    def _disk_label(self) -> str:
        """Return the Windows system drive, falling back safely elsewhere."""
        if platform.system() == "Windows":
            return "C:\\"
        return "/"

    @staticmethod
    def _format_rate(value: float) -> str:
        units = ("B/s", "KB/s", "MB/s", "GB/s")
        for unit in units:
            if value < 1024 or unit == units[-1]:
                return f"{value:4.1f} {unit}"
            value /= 1024
        return "0 B/s"

    def _network_rates(self) -> tuple[str, str]:
        counters = psutil.net_io_counters()
        now = monotonic()
        current = NetworkCounter(counters.bytes_sent, counters.bytes_recv, now)
        if self.network is None:
            self.network = current
            return "0 B/s", "0 B/s"
        elapsed = max(now - self.network.timestamp, 0.001)
        up = self._format_rate((current.sent - self.network.sent) / elapsed)
        down = self._format_rate((current.received - self.network.received) / elapsed)
        self.network = current
        return up, down

    @staticmethod
    def _temperature() -> str:
        """Get a temperature when the current Windows sensor driver exposes one."""
        try:
            sensors = psutil.sensors_temperatures()
            readings = [item.current for entries in sensors.values() for item in entries]
            if readings:
                return f"{max(readings):.0f}°C"
        except (AttributeError, OSError):
            pass
        return "N/A"

    def _stats_text(self) -> str:
        cpu = psutil.cpu_percent(interval=None)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(self.disk_label)
        up, down = self._network_rates()
        battery = psutil.sensors_battery()
        battery_text = "Desktop"
        if battery:
            state = "Charging" if battery.power_plugged else "Battery"
            battery_text = f"{battery.percent:4.0f}% {state}"

        return (
            f"CPU       {cpu:5.1f}%   {self._temperature()}\n"
            f"RAM       {memory.percent:5.1f}%   {memory.used / 2**30:4.1f} GB\n"
            f"Disk (C)  {disk.percent:5.1f}%   {disk.free / 2**30:4.0f} GB free\n"
            f"Network  ↓ {down}\n"
            f"         ↑ {up}\n"
            f"Power     {battery_text}"
        )

    def _update(self) -> None:
        try:
            self.canvas.itemconfigure(self.stats_id, text=self._stats_text())
        except (OSError, psutil.Error) as error:
            self.canvas.itemconfigure(self.stats_id, text=f"Sensor error\n{error}")
        self.root.after(REFRESH_MS, self._update)

    def _start_drag(self, event: tk.Event) -> None:
        self.drag_x, self.drag_y = event.x, event.y

    def _drag(self, event: tk.Event) -> None:
        x = self.root.winfo_x() + event.x - self.drag_x
        y = self.root.winfo_y() + event.y - self.drag_y
        self.root.geometry(f"+{x}+{y}")

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    HardwareOverlay().run()
