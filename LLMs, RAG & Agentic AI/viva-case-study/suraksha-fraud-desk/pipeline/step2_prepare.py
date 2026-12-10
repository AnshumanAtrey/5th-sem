"""Step 2: clean, map labels to the case's three boxes, split train/test, build the new-scam set."""
from src.data import prepare
from src.io_utils import save_table


def main():
    summary = save_table(prepare.build(), "data_summary")
    print(summary.to_string(index=False))
    new = prepare.load("new_scam")
    print(new.groupby(["source", "label"]).size().to_string())


if __name__ == "__main__":
    main()
