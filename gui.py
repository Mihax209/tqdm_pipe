import tkinter as tk
from tkinter import ttk
from multiprocessing import Process, Queue
from typing import Optional

from father_main import ProgressUpdate, run_command


COMMANDS = ["process", "download", "train"]


def poll(root: tk.Tk, queue: Queue[Optional[ProgressUpdate]], bar: ttk.Progressbar,
         vars_: dict, buttons: list[ttk.Button]) -> None:
    """Called on the main thread every 100 ms to drain the queue and refresh the GUI."""
    try:
        while True:
            msg = queue.get_nowait()
            if msg is None:
                _reset(bar, vars_)
                _set_buttons(buttons, enabled=True)
                return                              # sentinel received — stop polling
            _apply(msg, bar, vars_)
    except Exception:
        pass                                        # queue empty — nothing to do yet

    root.after(100, poll, root, queue, bar, vars_, buttons)


def _apply(msg: ProgressUpdate, bar: ttk.Progressbar, vars_: dict) -> None:
    pct = (msg.n / msg.total * 100) if msg.total else 0
    bar["value"] = pct

    vars_["desc"].set(msg.desc)
    vars_["progress"].set(f"{msg.n} / {msg.total}  ({pct:.1f}%)")
    vars_["rate"].set(f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "—")
    vars_["elapsed"].set(f"{msg.elapsed:.1f} s")
    vars_["eta"].set(f"{msg.eta:.1f} s" if msg.eta is not None else "—")
    vars_["status"].set("Running…")


def _reset(bar: ttk.Progressbar, vars_: dict) -> None:
    bar["value"] = 0
    for key in vars_:
        vars_[key].set("—")
    vars_["status"].set("Idle")


def _set_buttons(buttons: list[ttk.Button], enabled: bool) -> None:
    state = "normal" if enabled else "disabled"
    for btn in buttons:
        btn["state"] = state


def start_command(command: str, root: tk.Tk, bar: ttk.Progressbar,
                  vars_: dict, buttons: list[ttk.Button]) -> None:
    q: Queue[Optional[ProgressUpdate]] = Queue()

    p = Process(target=run_command, args=(q, command))
    p.start()

    _set_buttons(buttons, enabled=False)
    vars_["status"].set("Running…")
    root.after(100, poll, root, q, bar, vars_, buttons)


def build_gui(root: tk.Tk) -> tuple[ttk.Progressbar, dict, list[ttk.Button]]:
    root.title("tqdm Progress Monitor")
    root.resizable(False, False)

    pad = {"padx": 12, "pady": 4}

    # buttons
    buttons: list[ttk.Button] = []
    btn_frame = tk.Frame(root)
    btn_frame.grid(row=0, column=0, columnspan=2, padx=12, pady=(14, 4))
    for cmd in COMMANDS:
        btn = ttk.Button(btn_frame, text=cmd.capitalize(), width=12)
        btn.pack(side="left", padx=6)
        buttons.append(btn)

    # progress bar
    bar = ttk.Progressbar(root, length=420, maximum=100, mode="determinate")
    bar.grid(row=1, column=0, columnspan=2, padx=12, pady=(4, 6), sticky="ew")

    # metadata labels
    vars_ = {k: tk.StringVar(value="—") for k in ("desc", "progress", "rate", "elapsed", "eta", "status")}
    vars_["status"].set("Idle")

    rows = [
        ("Task",     "desc"),
        ("Progress", "progress"),
        ("Rate",     "rate"),
        ("Elapsed",  "elapsed"),
        ("ETA",      "eta"),
        ("Status",   "status"),
    ]
    for i, (label, key) in enumerate(rows, start=2):
        tk.Label(root, text=f"{label}:", anchor="e", width=10).grid(row=i, column=0, **pad, sticky="e")
        tk.Label(root, textvariable=vars_[key], anchor="w", width=28).grid(row=i, column=1, **pad, sticky="w")

    return bar, vars_, buttons


if __name__ == "__main__":
    root = tk.Tk()
    bar, vars_, buttons = build_gui(root)

    for btn, cmd in zip(buttons, COMMANDS):
        btn.configure(command=lambda c=cmd: start_command(c, root, bar, vars_, buttons))

    root.mainloop()
