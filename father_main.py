import io
import threading
from collections.abc import Callable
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


def progress_listener(
    queue: Queue[Optional[ProgressUpdate]],
    on_update: Callable[[ProgressUpdate], None],
    on_done: Callable[[], None],
) -> None:
    while True:
        msg = queue.get()              # blocking — no polling needed
        if msg is None:
            on_done()
            break
        on_update(msg)


def launch_command(
    command: str,
    on_update: Callable[[ProgressUpdate], None],
    on_done: Callable[[], None],
) -> None:
    q: Queue[Optional[ProgressUpdate]] = Queue()

    Process(target=run_command, args=(q, command)).start()
    threading.Thread(target=progress_listener, args=(q, on_update, on_done), daemon=True).start()
