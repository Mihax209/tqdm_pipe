import tkinter as tk
from tkinter import ttk

from father_main import ProgressUpdate, launch_command


COMMANDS = ["process", "download", "train"]


def _apply(msg: ProgressUpdate, bar: ttk.Progressbar, vars_: dict) -> None:
    pct = (msg.n / msg.total * 100) if msg.total else 0
    bar["value"] = pct

    vars_["desc"].set(msg.desc)
    vars_["progress"].set(f"{msg.n}/{msg.total} ({pct:.0f}%)")
    vars_["rate"].set(f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "—")
    vars_["elapsed"].set(f"{msg.elapsed:.1f}s")
    vars_["eta"].set(f"ETA {msg.eta:.1f}s" if msg.eta is not None else "—")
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
    _set_buttons(buttons, enabled=False)
    vars_["status"].set("Running…")

    def on_update(msg: ProgressUpdate) -> None:
        root.after(0, lambda: _apply(msg, bar, vars_))

    def on_done() -> None:
        root.after(0, lambda: (_reset(bar, vars_), _set_buttons(buttons, enabled=True)))

    launch_command(command, on_update, on_done)


def _sep(parent: tk.Frame) -> None:
    """Thin vertical separator between label groups."""
    ttk.Separator(parent, orient="vertical").pack(side="left", fill="y", padx=6, pady=4)


def build_gui(root: tk.Tk) -> tuple[ttk.Progressbar, dict, list[ttk.Button]]:
    root.title("tqdm Progress Monitor")
    root.resizable(False, False)

    # ── row 0: buttons ────────────────────────────────────────────────────────
    buttons: list[ttk.Button] = []
    btn_frame = tk.Frame(root)
    btn_frame.pack(side="top", pady=(14, 6))
    for cmd in COMMANDS:
        btn = ttk.Button(btn_frame, text=cmd.capitalize(), width=12)
        btn.pack(side="left", padx=6)
        buttons.append(btn)

    # ── row 1: single horizontal progress row ────────────────────────────────
    vars_ = {k: tk.StringVar(value="—") for k in ("desc", "progress", "rate", "elapsed", "eta", "status")}
    vars_["status"].set("Idle")

    row = tk.Frame(root)
    row.pack(side="top", padx=12, pady=(0, 14), fill="x")

    # left of bar ── desc · progress
    tk.Label(row, textvariable=vars_["desc"],     width=12, anchor="e").pack(side="left")
    tk.Label(row, textvariable=vars_["progress"], width=14, anchor="e").pack(side="left", padx=(4, 0))

    _sep(row)

    # the bar
    bar = ttk.Progressbar(row, length=200, maximum=100, mode="determinate")
    bar.pack(side="left")

    _sep(row)

    # right of bar ── rate · elapsed · eta · status
    tk.Label(row, textvariable=vars_["rate"],    width=14, anchor="w").pack(side="left")
    tk.Label(row, textvariable=vars_["elapsed"], width=7,  anchor="w").pack(side="left")
    tk.Label(row, textvariable=vars_["eta"],     width=10, anchor="w").pack(side="left")
    tk.Label(row, textvariable=vars_["status"],  width=9,  anchor="w").pack(side="left")

    return bar, vars_, buttons


if __name__ == "__main__":
    root = tk.Tk()
    bar, vars_, buttons = build_gui(root)

    for btn, cmd in zip(buttons, COMMANDS):
        btn.configure(command=lambda c=cmd: start_command(c, root, bar, vars_, buttons))

    root.mainloop()
