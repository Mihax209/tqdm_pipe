import io
import threading
from dataclasses import dataclass
from multiprocessing import Process, Queue
from typing import Optional
from click.testing import CliRunner


@dataclass
class ProgressUpdate:
    desc: str
    n: int
    total: Optional[int]
    elapsed: float
    rate: Optional[float]
    unit: str
    postfix: Optional[dict]


def run_command(queue):
    import tqdm as tqdm_module

    _orig = tqdm_module.tqdm

    class QueueTqdm(_orig):
        def __init__(self, *args, **kwargs):
            kwargs['file'] = io.StringIO()    # absorb any stray writes from close()
            super().__init__(*args, **kwargs)

        def display(self, msg=None, pos=None):
            fd = self.format_dict
            queue.put(ProgressUpdate(
                desc=fd.get('prefix') or '',
                n=fd['n'],
                total=fd.get('total'),
                elapsed=fd.get('elapsed', 0.0),
                rate=fd.get('rate'),
                unit=fd.get('unit', 'it'),
                postfix=fd.get('postfix'),
            ))
            # do NOT call super() — no text output wanted

    tqdm_module.tqdm = QueueTqdm
    tqdm_module.std.tqdm = QueueTqdm

    from main import cli

    CliRunner().invoke(cli, ["process"])
    queue.put(None)  # signals the listener that no more messages are coming,
                     # so it can exit its while-loop cleanly instead of blocking on queue.get() forever


def watch(process):
    process.join()
    print(f"\n[watcher] Process finished (pid={process.pid})")


def progress_listener(queue):
    while True:
        msg = queue.get()
        if msg is None:
            break
        pct = f"{msg.n / msg.total * 100:.1f}%" if msg.total else str(msg.n)
        rate = f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "?"
        print(f"[father] {msg.desc}: {pct} ({msg.n}/{msg.total}) | {rate} | {msg.elapsed:.1f}s elapsed")


if __name__ == "__main__":
    q = Queue()

    p = Process(target=run_command, args=(q,))
    p.start()
    print(f"Spawned process (pid={p.pid}), main thread is free.\n")

    listener = threading.Thread(target=progress_listener, args=(q,), daemon=True)
    listener.start()

    watcher = threading.Thread(target=watch, args=(p,), daemon=True)
    watcher.start()

    watcher.join()
    listener.join()
