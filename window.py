"""Window with the current status, the last 24 hours and two buttons. Opened by window.cmd.

It is optional: the scheduled task keeps monitoring even if the window is closed.
"""
import ctypes
import queue
import threading
import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

import wifi_watchdog as ww
from log_reader import (current_status, find_number, last_check, last_measured, parse_line,
                        read_log)
from wifi_watchdog import msg

HOURS = 24
SECONDS_BETWEEN_UPDATES = 30
MINUTES_AFTER_RESTART = 10      # the router needs time to boot before restarting it again

BACKGROUND, PANEL, GRID = "#f4f4f4", "#ffffff", "#e4e4e4"
TEXT, SOFT_TEXT, LINE, RESTART_LINE = "#191919", "#666666", "#257de0", "#dc3c3d"
# colour and symbol of each status: the symbol also tells them apart without colour
STATUS = {"good": ("#0aac23", "✓"), "bad": ("#dc3c3d", "!"), "ignore": ("#fbb315", "?"),
          "restarting": ("#fbb315", "↻"), "no_data": ("#8c8c8c", "–")}


def number(value, unit, decimals=0):
    """'19.4 Mbps', with a comma in Spanish; a dash if there is no value."""
    if value is None:
        return "–"
    text = f"{value:.{decimals}f}"
    return (text.replace(".", ",") if ww.LANGUAGE == "es" else text) + unit


def in_use_note(check):
    """Explains why there is no latency or loss when the PC itself was using the network."""
    traffic = find_number("in use at", check["text"]) if check else None
    return "" if traffic is None else " " + msg("win_in_use", speed=number(traffic, " Mbps", 1))


# ---------- actions (they run in a second thread, so that the window does not freeze) ----------
def check_now():
    """Takes a measurement without restarting or writing it in the log."""
    if not ww.on_network():
        return msg("off_network", wifi=ww.WIFI_NAME), None
    r = ww.measure(True)
    verdict, reason = ww.evaluate(r)
    line = f"{verdict.upper()} {reason}{ww.home_details(r)}"
    return msg("win_checked"), {"time": datetime.now(), **parse_line(line)}


def save_attempt(moment):
    s = ww.read_json(ww.STATE)
    attempts = [t for t in s.get("attempts", []) if t != moment]
    ww.save_json(ww.STATE, {**s, "failures": 0, "attempts": attempts + [moment]})


def restart_now():
    """Restarts the router and saves the attempt, so that the task counts it in its limits."""
    attempts, now = ww.read_json(ww.STATE).get("attempts", []), time.time()
    if attempts and now - attempts[-1] < MINUTES_AFTER_RESTART * 60:
        return msg("win_too_recent", minutes=MINUTES_AFTER_RESTART), None
    save_attempt(now)
    try:
        restarted = ww.restart_router()
    finally:
        save_attempt(now)   # again, in case a check was running and wrote its own state
    return msg("win_restarted" if restarted else "win_not_restarted"), None


# ---------- chart ----------
class Chart(tk.Canvas):
    """Line chart of one value over the last hours."""

    def __init__(self, parent, title, unit, decimals, key, max_gap, scale):
        super().__init__(parent, bg=PANEL, highlightthickness=0, height=round(140 * scale))
        self.title, self.unit, self.decimals, self.key = title, unit, decimals, key
        self.max_gap = timedelta(minutes=max_gap)   # longer gaps are left blank, not joined
        self.scale_factor = scale
        self.points, self.restarts, self.now = [], [], datetime.now()
        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Motion>", lambda event: self.show_value(event.x))
        self.bind("<Leave>", lambda event: self.delete("hover"))

    def update_data(self, entries, now):
        self.now = now
        self.points = [(e["time"], e[self.key]) for e in entries if e[self.key] is not None]
        self.restarts = [e["time"] for e in entries if e["kind"] == "RESTART"]
        self.draw()

    def px(self, n):
        return round(n * self.scale_factor)

    def x(self, moment):
        part = 1 - (self.now - moment) / timedelta(hours=HOURS)
        return self.left + part * (self.right - self.left)

    def y(self, value):
        return self.bottom - value / self.top_value * (self.bottom - self.top)

    def draw(self):
        self.delete("all")
        self.left, self.right = self.px(46), self.winfo_width() - self.px(16)
        self.top, self.bottom = self.px(34), self.winfo_height() - self.px(24)
        self.create_text(self.px(12), self.px(14), text=self.title, anchor="w", fill=TEXT,
                         font=("Segoe UI", 10, "bold"))
        highest = max((v for _, v in self.points), default=0)
        step = next(s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 5000, 10**9)
                    if s * 3 >= highest)
        self.top_value = step * 3
        for i in range(4):
            y = self.y(step * i)
            self.create_line(self.left, y, self.right, y, fill=GRID)
            self.create_text(self.left - self.px(6), y, text=step * i, anchor="e",
                             fill=SOFT_TEXT, font=("Segoe UI", 8))
        hour = self.now.replace(minute=0, second=0, microsecond=0)
        for i in range(HOURS):
            moment = hour - timedelta(hours=i)
            if moment.hour % 4 == 0:
                self.create_text(self.x(moment), self.bottom + self.px(12), fill=SOFT_TEXT,
                                 text=f"{moment:%H:%M}", font=("Segoe UI", 8))
        for moment in self.restarts:
            x = self.x(moment)
            self.create_line(x, self.top, x, self.bottom, fill=RESTART_LINE, dash=(4, 3))
            self.create_text(x, self.top - self.px(7), text=msg("win_restart_mark"), fill=SOFT_TEXT,
                             font=("Segoe UI", 8))
        if not self.points:
            self.create_text((self.left + self.right) / 2, (self.top + self.bottom) / 2,
                             text=msg("win_empty_chart"), fill=SOFT_TEXT, font=("Segoe UI", 9))
        for group in self.groups():
            spots = [(self.x(moment), self.y(value)) for moment, value in group]
            if len(spots) > 1:
                self.create_line(spots, fill=LINE, width=self.px(2), joinstyle="round")
            else:
                self.dot(*spots[0], 3)

    def groups(self):
        """Splits the points where there was a long time without measuring."""
        groups = []
        for point in self.points:
            if groups and point[0] - groups[-1][-1][0] <= self.max_gap:
                groups[-1].append(point)
            else:
                groups.append([point])
        return groups

    def dot(self, x, y, radius, tags=()):
        r = self.px(radius)
        self.create_oval(x - r, y - r, x + r, y + r, fill=LINE, outline=PANEL, tags=tags)

    def show_value(self, mouse_x):
        self.delete("hover")
        if not self.points:
            return
        moment, value = min(self.points, key=lambda p: abs(self.x(p[0]) - mouse_x))
        x = self.x(moment)
        self.create_line(x, self.top, x, self.bottom, fill=SOFT_TEXT, tags="hover")
        self.dot(x, self.y(value), 4, "hover")
        self.create_text(self.right, self.px(14), anchor="e", fill=TEXT, tags="hover",
                         text=f"{moment:%H:%M}   {number(value, self.unit, self.decimals)}",
                         font=("Segoe UI", 10, "bold"))


# ---------- window ----------
class Window:
    def __init__(self, root):
        self.root, self.results, self.manual = root, queue.Queue(), None
        self.scale = root.winfo_fpixels("1i") / 96     # 1.5 on a screen at 150 %
        root.title("wifi-watchdog")
        root.configure(bg=BACKGROUND)
        root.geometry(f"{self.px(780)}x{self.px(720)}")
        root.minsize(self.px(640), self.px(600))
        ttk.Style(root).configure("TButton", padding=(self.px(10), self.px(4)))
        self.create_status()
        self.create_values()
        self.speed = Chart(root, msg("win_speed_chart"), " Mbps", 1, "download", 45, self.scale)
        self.latency = Chart(root, msg("win_latency_chart"), " ms", 0, "latency", 15, self.scale)
        for chart in (self.speed, self.latency):
            chart.pack(fill="x", padx=self.px(16), pady=(0, self.px(10)))
        self.create_events()
        self.refresh()

    def px(self, n):
        return round(n * self.scale)

    def label(self, parent, size, color=TEXT, bold=False, **options):
        return tk.Label(parent, bg=parent["bg"], fg=color, anchor="w",
                        font=("Segoe UI", size, "bold" if bold else "normal"), **options)

    def create_status(self):
        frame = tk.Frame(self.root, bg=BACKGROUND)
        frame.pack(fill="x", padx=self.px(16), pady=self.px(14))
        size = self.px(46)
        self.light = tk.Canvas(frame, width=size, height=size, bg=BACKGROUND, highlightthickness=0)
        self.light.pack(side="left")
        self.restart_button = ttk.Button(frame, text=msg("win_restart"), command=self.ask_restart)
        if ww.RESTART:
            self.restart_button.pack(side="right", padx=(self.px(8), 0))
        self.check_button = ttk.Button(frame, text=msg("win_check"),
                                       command=lambda: self.run(check_now, "measuring"))
        self.check_button.pack(side="right")
        texts = tk.Frame(frame, bg=BACKGROUND)
        texts.pack(side="left", padx=self.px(12), fill="x", expand=True)
        self.status_text = self.label(texts, 15, bold=True)
        self.status_text.pack(fill="x")
        self.detail_text = self.label(texts, 9, SOFT_TEXT, justify="left", wraplength=self.px(400))
        self.detail_text.pack(fill="x")

    def create_values(self):
        frame = tk.Frame(self.root, bg=BACKGROUND)
        frame.pack(fill="x", padx=self.px(16), pady=(0, self.px(10)))
        self.values, self.names = {}, {}
        for i, name in enumerate(("download", "latency", "loss", "band")):
            box = tk.Frame(frame, bg=PANEL, padx=self.px(12), pady=self.px(8))
            box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else self.px(10), 0))
            frame.columnconfigure(i, weight=1, uniform="values")
            self.names[name] = self.label(box, 9, SOFT_TEXT, text=msg("win_" + name))
            self.names[name].pack(fill="x")
            self.values[name] = self.label(box, 15, bold=True)
            self.values[name].pack(fill="x")

    def create_events(self):
        frame = tk.Frame(self.root, bg=PANEL)
        frame.pack(fill="both", expand=True, padx=self.px(16), pady=(0, self.px(16)))
        self.label(frame, 10, bold=True, text=msg("win_events")).pack(
            fill="x", padx=self.px(12), pady=self.px(6))
        self.bar = ttk.Scrollbar(frame)
        self.events = tk.Text(frame, bg=PANEL, fg=TEXT, font=("Segoe UI", 9), relief="flat",
                              height=4, wrap="word", padx=self.px(12), yscrollcommand=self.move_bar,
                              state="disabled", spacing3=self.px(3), highlightthickness=0,
                              tabs=self.px(90), cursor="arrow")
        self.events.pack(side="left", fill="both", expand=True)
        self.bar.config(command=self.events.yview)

    def move_bar(self, first, last):
        """Shows the scroll bar only when the list does not fit."""
        self.bar.set(first, last)
        if float(first) <= 0 and float(last) >= 1:
            self.bar.pack_forget()
        else:
            self.bar.pack(side="right", fill="y", before=self.events)

    def refresh(self):
        """Reads the log again and repeats itself every 30 seconds."""
        self.show()
        self.root.after(SECONDS_BETWEEN_UPDATES * 1000, self.refresh)

    def show(self):
        now = datetime.now()
        files = [ww.LOG.with_suffix(".previous.log"), ww.LOG]
        entries = read_log(files, now - timedelta(hours=HOURS))
        self.speed.update_data(entries, now)
        self.latency.update_data(entries, now)
        self.show_events(entries)
        if self.manual:     # the result of "Check now" counts until the task writes a newer one
            entries = sorted(entries + [self.manual], key=lambda e: e["time"])
        self.show_status(current_status(entries, now), last_check(entries))
        check = last_check(entries)
        self.show_value("download", last_measured(entries, "download"), check, " Mbps", 1)
        # without internet, an old latency would be misleading: only a good check keeps the last one
        for name, unit in (("latency", " ms"), ("loss", " %")):
            keep = check and check["kind"] == "GOOD"
            self.show_value(name, last_measured(entries, name) if keep else check, check, unit)
        band = (check["band"] if check else None) or "–"
        self.values["band"].config(text=band.replace(".", ",") if ww.LANGUAGE == "es" else band)

    def show_value(self, name, entry, check, unit, decimals=0):
        """Writes a value and, if it is older than the last check, the time it was measured."""
        self.values[name].config(text=number(entry[name] if entry else None, unit, decimals))
        old = entry is not None and entry is not check
        self.names[name].config(text=msg("win_" + name) + (f" ({entry['time']:%H:%M})" if old else ""))

    def show_status(self, status, check):
        color, symbol = STATUS[status]
        size = self.px(46)
        self.light.delete("all")
        self.light.create_oval(2, 2, size - 2, size - 2, fill=color, outline="")
        self.light.create_text(size / 2, size / 2, text=symbol, font=("Segoe UI", 18, "bold"),
                               fill=TEXT if color == "#fbb315" else "white")
        self.status_text.config(text=msg("win_status_" + status))
        if str(self.check_button["state"]) == "disabled":
            return      # an action is running: its message stays
        moment = f"{check['time']:%H:%M}" if check else "–"
        note = in_use_note(check) if status == "good" else ""
        self.detail_text.config(text=msg("win_detail_" + status, time=moment) + note)

    def show_events(self, entries):
        lines = [f"{e['time']:%d/%m %H:%M}\t{' '.join(e['text'].split())}"
                 for e in reversed(entries) if e["kind"] != "GOOD"]
        text = "\n".join(lines) or msg("win_no_events")
        if text != self.events.get("1.0", "end-1c"):    # so as not to move the list while reading
            self.events.config(state="normal")
            self.events.delete("1.0", "end")
            self.events.insert("1.0", text)
            self.events.config(state="disabled")

    # ---------- buttons ----------
    def ask_restart(self):
        if messagebox.askyesno("wifi-watchdog", msg("win_ask_restart"), icon="warning", default="no"):
            self.run(restart_now, "win_restarting")

    def run(self, action, message):
        """Starts an action in another thread and waits for its result without freezing."""
        self.set_buttons("disabled")
        self.detail_text.config(text=msg(message))

        def work():
            try:
                self.results.put(action())
            except Exception as e:
                self.results.put((f"{type(e).__name__}: {e}", None))

        threading.Thread(target=work, daemon=True).start()
        self.root.after(200, self.wait_result)

    def wait_result(self):
        try:
            message, entry = self.results.get_nowait()
        except queue.Empty:
            self.root.after(200, self.wait_result)
            return
        self.manual = entry or self.manual
        self.set_buttons("normal")
        self.show()
        self.detail_text.config(text=message + in_use_note(entry))

    def set_buttons(self, state):
        self.check_button.config(state=state)
        self.restart_button.config(state=state)


def main():
    if hasattr(ctypes, "windll"):
        ctypes.windll.shcore.SetProcessDpiAwareness(1)      # sharp text on high-resolution screens
    root = tk.Tk()
    # without a console, an error would go unnoticed
    root.report_callback_exception = lambda kind, e, trace: messagebox.showerror(
        "wifi-watchdog", f"{kind.__name__}: {e}")
    if not ww.WIFI_NAME:
        root.withdraw()
        messagebox.showinfo("wifi-watchdog", msg("win_not_installed"))
        return
    try:
        Window(root)
    except Exception as e:
        messagebox.showerror("wifi-watchdog", f"{type(e).__name__}: {e}")
        return
    root.mainloop()


if __name__ == "__main__":
    main()
