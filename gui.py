import tkinter as tk
from tkinter import ttk

from father_main import ProgressUpdate, launch_command


COMMANDS = ["process", "download", "train"]


def _sep(parent: tk.Frame) -> None:
    """Thin vertical separator between label groups."""
    ttk.Separator(parent, orient="vertical").pack(side="left", fill="y", padx=6, pady=4)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("tqdm Progress Monitor")
        self.resizable(True, False)
        self.buttons = self._build_buttons()
        self._progress_bar, self.bar_vars = self._build_progress_bar()

    # ── widget builders ───────────────────────────────────────────────────────

    def _build_buttons(self) -> list[ttk.Button]:
        frame = tk.Frame(self)
        frame.pack(side="top", pady=(14, 6))
        buttons = []
        for cmd in COMMANDS:
            btn = ttk.Button(frame, text=cmd.capitalize(), width=12,
                             command=lambda c=cmd: self.run(c))
            btn.pack(side="left", padx=6)
            buttons.append(btn)
        return buttons

    def _build_progress_bar(self) -> tuple[ttk.Progressbar, dict[str, tk.StringVar]]:
        bar_vars = {k: tk.StringVar(value="—")
                    for k in ("desc", "progress", "rate", "elapsed", "eta", "status")}
        bar_vars["status"].set("Idle")

        progress_bar_frame = tk.Frame(self)
        progress_bar_frame.pack(side="top", padx=12, pady=(0, 14), fill="x")

        # left of bar ── desc · progress
        tk.Label(progress_bar_frame, textvariable=bar_vars["desc"],     width=12, anchor="e").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["progress"], width=14, anchor="e").pack(side="left", padx=(4, 0))

        _sep(progress_bar_frame)

        bar = ttk.Progressbar(progress_bar_frame, length=200, maximum=100, mode="determinate")
        bar.pack(side="left", fill="x", expand=True)

        _sep(progress_bar_frame)

        # right of bar ── rate · elapsed · eta · status
        tk.Label(progress_bar_frame, textvariable=bar_vars["rate"],    width=14, anchor="w").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["elapsed"], width=7,  anchor="w").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["eta"],     width=10, anchor="w").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["status"],  width=9,  anchor="w").pack(side="left")

        return bar, bar_vars

    # ── progress bar logic ────────────────────────────────────────────────────

    def _update_bar(self, msg: ProgressUpdate) -> None:
        pct = (msg.n / msg.total * 100) if msg.total else 0
        self._progress_bar["value"] = pct
        self.bar_vars["desc"].set(msg.desc)
        self.bar_vars["progress"].set(f"{msg.n}/{msg.total} ({pct:.0f}%)")
        self.bar_vars["rate"].set(f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "—")
        self.bar_vars["elapsed"].set(f"{msg.elapsed:.1f}s")
        self.bar_vars["eta"].set(f"ETA {msg.eta:.1f}s" if msg.eta is not None else "—")
        self.bar_vars["status"].set("Running…")

    def _reset_bar(self) -> None:
        self._progress_bar["value"] = 0
        for v in self.bar_vars.values():
            v.set("—")
        self.bar_vars["status"].set("Idle")

    # ── button state ──────────────────────────────────────────────────────────

    def _set_buttons(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in self.buttons:
            btn["state"] = state

    # ── command launching ─────────────────────────────────────────────────────

    def run(self, command: str) -> None:
        self._set_buttons(enabled=False)
        self.bar_vars["status"].set("Running…")

        def on_update(msg: ProgressUpdate) -> None:
            self.after(0, lambda: self._update_bar(msg))

        def on_done() -> None:
            self.after(0, lambda: (self._reset_bar(), self._set_buttons(enabled=True)))

        launch_command(command, on_update, on_done)


if __name__ == "__main__":
    App().mainloop()
