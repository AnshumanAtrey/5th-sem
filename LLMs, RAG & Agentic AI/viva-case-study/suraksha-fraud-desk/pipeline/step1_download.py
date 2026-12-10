"""Step 1: download the three public datasets into data/raw/ (skips files already there; --force re-downloads)."""
import argparse

from src.data import sources


def main(force=False):
    for name, (path, size, fresh) in sources.fetch_all(force=force).items():
        print(f"  {name:<10} {size / 1024:>8.0f} KB  {'downloaded' if fresh else 'already here'}  {path.name}")
    print(f"  Mendeley licence: {sources.mendeley_licence()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    main(ap.parse_args().force)
