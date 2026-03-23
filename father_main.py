import threading
from multiprocessing import Process, Queue
from click.testing import CliRunner


class QueueStream:
    """File-like object that forwards tqdm writes to a multiprocessing Queue."""
    def __init__(self, queue):       # queue is the shared multiprocessing.Queue
        self._queue = queue

    def write(self, s):
        if s:
            self._queue.put(s)

    def flush(self):
        pass

    def isatty(self):
        return True  # tqdm only sends writes on every update if it thinks it's a TTY;
                     # returning False would make it skip intermediate updates and only
                     # write the final completed bar — defeating the real-time streaming


def run_command(queue):              # queue passed from __main__ via Process(args=(q,))
    import tqdm as tqdm_module

    _orig = tqdm_module.tqdm

    class QueueTqdm(_orig):
        def __init__(self, *args, **kwargs):
            kwargs['file'] = QueueStream(queue)   # queue captured from run_command scope
            super().__init__(*args, **kwargs)

    tqdm_module.tqdm = QueueTqdm          # patch tqdm.tqdm
    tqdm_module.std.tqdm = QueueTqdm      # patch tqdm.std.tqdm (used internally)

    from main import cli                  # imported here so it picks up patched tqdm

    result = CliRunner().invoke(cli, ["process"])
    if result.output:
        print(result.output)
    print(f"Exit code: {result.exit_code}")
    queue.put(None)                       # sentinel: no more messages


def watch(process):
    process.join()
    print(f"\n[watcher] Process finished (pid={process.pid})")


def progress_listener(queue):            # queue passed from __main__ via Thread(args=(q,))
    while True:
        msg = queue.get()
        if msg is None:
            break
        print(f"[father] {msg}", end='', flush=True)


if __name__ == "__main__":
    q = Queue()                          # created here, shared by both Process and Thread

    p = Process(target=run_command, args=(q,))
    p.start()
    print(f"Spawned process (pid={p.pid}), main thread is free.\n")

    listener = threading.Thread(target=progress_listener, args=(q,), daemon=True)
    listener.start()

    watcher = threading.Thread(target=watch, args=(p,), daemon=True)
    watcher.start()

    watcher.join()
    listener.join()
