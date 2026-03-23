import io
import threading
from typing import Optional
from dataclasses import dataclass
from multiprocessing import Process, Queue
from click.testing import CliRunner


@dataclass
class ProgressUpdate:
    desc: str
    n: int
    total: int | None
    elapsed: float
    rate: float | None
    eta: float | None   # seconds remaining, computed as (total - n) / rate
    unit: str
    postfix: dict | None


def _patch_tqdm(queue: Queue[Optional[ProgressUpdate]]):
    import tqdm as tqdm_module

    _orig = tqdm_module.tqdm

    class QueueTqdm(_orig):
        def __init__(self, *args, **kwargs):
            kwargs['file'] = io.StringIO()    # absorb any stray writes from close()
            super().__init__(*args, **kwargs)

        def display(self, msg=None, pos=None):
            fd = self.format_dict
            n, total, rate = fd['n'], fd.get('total'), fd.get('rate')
            eta: float | None = (total - n) / rate if rate and total else None
            queue.put(ProgressUpdate(
                desc=fd.get('prefix') or '',
                n=n,
                total=total,
                elapsed=fd.get('elapsed', 0.0),
                rate=rate,
                eta=eta,
                unit=fd.get('unit', 'it'),
                postfix=fd.get('postfix'),
            ))
            # do NOT call super() — no text output wanted

    tqdm_module.tqdm = QueueTqdm
    tqdm_module.std.tqdm = QueueTqdm

    from main import cli  # imported here — after the patch, so main picks up QueueTqdm
    return cli


def run_command(queue: Queue[Optional[ProgressUpdate]], command: str = "process") -> None:
    cli = _patch_tqdm(queue)

    CliRunner().invoke(cli, [command])
    queue.put(None)  # signals the listener that no more messages are coming,
                     # so it can exit its while-loop cleanly instead of blocking on queue.get() forever


def watch(process: Process) -> None:
    process.join()
    print(f"\n[watcher] Process finished (pid={process.pid})")


def progress_listener(queue: Queue[Optional[ProgressUpdate]]) -> None:
    while True:
        msg = queue.get()
        if msg is None:
            break
        percent = f"{msg.n / msg.total * 100:.1f}%" if msg.total else str(msg.n)
        rate = f"{msg.rate:.2f} {msg.unit}/s" if msg.rate else "?"
        eta = f"{msg.eta:.1f}s" if msg.eta is not None else "?"
        print(f"[father] {msg.desc}: {percent} ({msg.n}/{msg.total}) | {rate} | elapsed: {msg.elapsed:.1f}s | eta: {eta}")


if __name__ == "__main__":
    q: Queue[Optional[ProgressUpdate]] = Queue()

    p = Process(target=run_command, args=(q,))
    p.start()
    print(f"Spawned process (pid={p.pid}), main thread is free.\n")

    listener = threading.Thread(target=progress_listener, args=(q,), daemon=True)
    listener.start()

    watcher = threading.Thread(target=watch, args=(p,), daemon=True)
    watcher.start()

    watcher.join()
    listener.join()
