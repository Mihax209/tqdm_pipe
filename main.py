import time
import click
from tqdm import tqdm


@click.group()
def cli():
    """Demo CLI with tqdm progress bars."""
    pass


@cli.command()
@click.option("--items", default=10, show_default=True, help="Number of items to process.")
def process(items):
    """Process a list of items."""
    for _ in tqdm(range(items), desc="Processing", unit="item"):
        time.sleep(3 / items)


@cli.command()
@click.option("--size", default=20, show_default=True, help="Number of chunks to download.")
def download(size):
    """Simulate a file download."""
    with tqdm(total=size, desc="Downloading", unit="KB", unit_scale=True) as bar:
        for _ in range(size):
            time.sleep(3 / size)
            bar.update(1)


@cli.command()
@click.option("--steps", default=5, show_default=True, help="Number of training steps.")
def train(steps):
    """Simulate a model training loop."""
    for step in tqdm(range(steps), desc="Training", unit="step"):
        time.sleep(3 / steps)


if __name__ == "__main__":
    cli()
