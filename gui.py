import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageColor, ImageDraw, ImageTk

from father_main import ProgressUpdate, launch_command


COMMANDS = ["process", "download", "train"]
_BG       = "#2b2b2b"

_SPINNER_FILE     = "spinner.png"
_SPINNER_N_FRAMES = 12    # 30° per step
_SPINNER_SIZE     = 20    # px
_SPINNER_INTERVAL = 80    # ms per frame


_LED_COLORS: dict[str, str] = {
    "idle":    "#505050",
    "running": "#3cc850",
    "error":   "#dc3c3c",
}
_LED_SIZE = 14


class Led(tk.Label):
    def __init__(self, parent: tk.Widget, size: int = _LED_SIZE, bg: str = _BG) -> None:
        super().__init__(parent, bg=bg)
        self._images = {state: self._render(color, size) for state, color in _LED_COLORS.items()}
        self.set("idle")

    def set(self, state: str) -> None:
        self.config(image=self._images[state])

    @staticmethod
    def _render(color: str, size: int, scale: int = 4) -> ImageTk.PhotoImage:
        rgb = ImageColor.getrgb(color)
        dimensions = size * scale
        img = Image.new("RGBA", (dimensions, dimensions), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        m = scale
        bbox = [m, m, dimensions - m - 1, dimensions - m - 1]

        draw.ellipse(bbox, fill=rgb + (255,))
        draw.ellipse(bbox, outline=tuple(max(0, c - 50) for c in rgb) + (255,), width=scale)

        return ImageTk.PhotoImage(img.resize((size, size), Image.Resampling.LANCZOS))


def _sep(parent: tk.Frame) -> None:
    """Thin vertical separator between label groups."""
    ttk.Separator(parent, orient="vertical").pack(side="left", fill="y", padx=6, pady=4)


def _load_spinner_frames() -> list[ImageTk.PhotoImage]:
    img = Image.open(_SPINNER_FILE).convert("RGBA").resize(
        (_SPINNER_SIZE, _SPINNER_SIZE), Image.Resampling.LANCZOS
    )
    return [
        ImageTk.PhotoImage(img.rotate(-i * 360 / _SPINNER_N_FRAMES, resample=Image.Resampling.BICUBIC))
        for i in range(_SPINNER_N_FRAMES)
    ]


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("tqdm Progress Monitor")
        self.resizable(True, False)
        self.configure(bg=_BG)
        self._spinner_frames = _load_spinner_frames()
        self._spinner_job: str | None = None
        self._spinner_idx: int = 0
        self.buttons = self._build_buttons()
        self._progress_bar, self.bar_vars, self._led = self._build_progress_bar()

    # ── widget builders ───────────────────────────────────────────────────────

    def _build_buttons(self) -> list[ttk.Button]:
        frame = tk.Frame(self, bg=_BG)
        frame.pack(side="top", pady=(14, 6))
        buttons = []
        for cmd in COMMANDS:
            btn = ttk.Button(frame, text=cmd.capitalize(), width=12,
                             command=lambda c=cmd: self.run(c))
            btn.pack(side="left", padx=6)
            buttons.append(btn)
        return buttons

    def _build_progress_bar(self) -> tuple[ttk.Progressbar, dict[str, tk.StringVar], Led]:
        bar_vars = {k: tk.StringVar(value="—")
                    for k in ("desc", "progress", "rate", "elapsed", "eta")}

        progress_bar_frame = tk.Frame(self, bg=_BG)
        progress_bar_frame.pack(side="top", padx=12, pady=(0, 14), fill="x")

        # left of bar ── desc · progress
        tk.Label(progress_bar_frame, textvariable=bar_vars["desc"],     width=12, anchor="e", bg=_BG, fg="white").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["progress"], width=14, anchor="e", bg=_BG, fg="white").pack(side="left", padx=(4, 0))

        _sep(progress_bar_frame)

        bar = ttk.Progressbar(progress_bar_frame, length=200, maximum=100, mode="determinate")
        bar.pack(side="left", fill="x", expand=True)

        _sep(progress_bar_frame)

        # right of bar ── rate · elapsed · eta · spinner
        tk.Label(progress_bar_frame, textvariable=bar_vars["rate"],    width=14, anchor="w", bg=_BG, fg="white").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["elapsed"], width=7,  anchor="w", bg=_BG, fg="white").pack(side="left")
        tk.Label(progress_bar_frame, textvariable=bar_vars["eta"],     width=10, anchor="w", bg=_BG, fg="white").pack(side="left")

        led = Led(progress_bar_frame, size=30)
        led.pack(side="left", padx=(4, 0))

        self._spinner_label = tk.Label(progress_bar_frame, bg=_BG,
                                       image=self._spinner_frames[0])
        self._spinner_label.pack(side="left", padx=(4, 0))

        return bar, bar_vars, led

    # ── spinner ───────────────────────────────────────────────────────────────

    def _spinner_start(self) -> None:
        self._spinner_idx = 0
        self._led.set("running")
        self._spinner_tick()

    def _spinner_stop(self) -> None:
        if self._spinner_job:
            self.after_cancel(self._spinner_job)
            self._spinner_job = None
        self._led.set("idle")
        self._spinner_label.config(image=self._spinner_frames[0])

    def _spinner_tick(self) -> None:
        self._spinner_label.config(image=self._spinner_frames[self._spinner_idx % _SPINNER_N_FRAMES])
        self._spinner_idx += 1
        self._spinner_job = self.after(_SPINNER_INTERVAL, self._spinner_tick)

    # ── progress bar logic ────────────────────────────────────────────────────

    def _update_bar(self, msg: ProgressUpdate) -> None:
        pct = (msg.n / msg.total * 100) if msg.total else 0
        self._progress_bar["value"] = pct
        self.bar_vars["desc"].set(msg.desc)
        self.bar_vars["progress"].set(f"{msg.n}/{msg.total} ({pct:.0f}%)")
        self.bar_vars["rate"].set(f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "—")
        self.bar_vars["elapsed"].set(f"{msg.elapsed:.1f}s")
        self.bar_vars["eta"].set(f"ETA {msg.eta:.1f}s" if msg.eta is not None else "—")

    def _reset_bar(self) -> None:
        self._progress_bar["value"] = 0
        for v in self.bar_vars.values():
            v.set("—")

    # ── button state ──────────────────────────────────────────────────────────

    def _set_buttons(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in self.buttons:
            btn["state"] = state

    # ── command launching ─────────────────────────────────────────────────────

    def run(self, command: str) -> None:
        self._set_buttons(enabled=False)
        self._spinner_start()

        def on_update(msg: ProgressUpdate) -> None:
            self.after(0, lambda: self._update_bar(msg))

        def on_done() -> None:
            self.after(0, lambda: (self._reset_bar(), self._set_buttons(enabled=True),
                                   self._spinner_stop()))

        launch_command(command, on_update, on_done)


if __name__ == "__main__":
    App().mainloop()
