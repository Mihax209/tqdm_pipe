import tkinter as tk
from tkinter import ttk
from multiprocessing import Process, Queue

from father_main import ProgressUpdate, run_command


def poll(root: tk.Tk, queue: Queue, bar: ttk.Progressbar, vars_: dict):
    """Called on the main thread every 100 ms to drain the queue and refresh the GUI."""
    try:
        while True:
            msg = queue.get_nowait()
            if msg is None:
                vars_["status"].set("Done")
                return                          # stop polling — sentinel received
            _apply(msg, bar, vars_)
    except Exception:
        pass                                    # queue empty — nothing to do yet

    root.after(100, poll, root, queue, bar, vars_)


def _apply(msg: ProgressUpdate, bar: ttk.Progressbar, vars_: dict):
    pct = (msg.n / msg.total * 100) if msg.total else 0
    bar["value"] = pct

    vars_["desc"].set(msg.desc)
    vars_["progress"].set(f"{msg.n} / {msg.total}  ({pct:.1f}%)")
    vars_["rate"].set(f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "—")
    vars_["elapsed"].set(f"{msg.elapsed:.1f} s")
    vars_["eta"].set(f"{msg.eta:.1f} s" if msg.eta is not None else "—")
    vars_["status"].set("Running…")


def build_gui(root: tk.Tk) -> tuple[ttk.Progressbar, dict]:
    root.title("tqdm Progress Monitor")
    root.resizable(False, False)

    pad = {"padx": 12, "pady": 4}

    # progress bar
    bar = ttk.Progressbar(root, length=420, maximum=100, mode="determinate")
    bar.grid(row=0, column=0, columnspan=2, padx=12, pady=(14, 6), sticky="ew")

    # string vars for labels
    vars_ = {k: tk.StringVar(value="—") for k in ("desc", "progress", "rate", "elapsed", "eta", "status")}

    rows = [
        ("Task",     "desc"),
        ("Progress", "progress"),
        ("Rate",     "rate"),
        ("Elapsed",  "elapsed"),
        ("ETA",      "eta"),
        ("Status",   "status"),
    ]
    for i, (label, key) in enumerate(rows, start=1):
        tk.Label(root, text=f"{label}:", anchor="e", width=10).grid(row=i, column=0, **pad, sticky="e")
        tk.Label(root, textvariable=vars_[key], anchor="w", width=28).grid(row=i, column=1, **pad, sticky="w")

    return bar, vars_


if __name__ == "__main__":
    q: Queue = Queue()

    p = Process(target=run_command, args=(q,))
    p.start()

    root = tk.Tk()
    bar, vars_ = build_gui(root)

    # start polling the queue from the main (tkinter) thread
    root.after(100, poll, root, q, bar, vars_)

    root.mainloop()
    p.join()
