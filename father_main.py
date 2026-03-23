import threading
from multiprocessing import Process
from click.testing import CliRunner
from main import cli


def run_command():
    result = CliRunner().invoke(cli, ["process"])
    print(result.output)
    print(f"Exit code: {result.exit_code}")


def watch(process: Process):
    process.join()
    print(f"Process finished (pid={process.pid})")


if __name__ == "__main__":
    p = Process(target=run_command)
    p.start()
    print(f"Spawned process (pid={p.pid}), main thread is free.")

    t = threading.Thread(target=watch, args=(p,), daemon=True)
    t.start()
    t.join()
