"""Step 9: export the results as JSON for the website (web/public/data/). Run the site with:
    cd web && bun run build && bun run start      then open http://localhost:3000"""
import argparse

from src.web import export


def main(skip_retrain=False):
    sizes = export.write_all(include_retrain=not skip_retrain)
    for name, size in sizes.items():
        print(f"  wrote web/public/data/{name}.json  ({size / 1024:.0f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-retrain", action="store_true", help="skip the slower retrain grid (~1 min)")
    main(ap.parse_args().skip_retrain)
