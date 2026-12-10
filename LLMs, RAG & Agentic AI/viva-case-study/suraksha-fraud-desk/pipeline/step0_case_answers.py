"""Step 0: answer Tasks 91.2, 91.3 and 91.4b from the case's own tables (no data, no API)."""
import pandas as pd

from src.case_paper import answers
from src.io_utils import save_json, save_table


def main():
    f1 = save_table(answers.f1_table(), "case_task_91_2_f1")
    costs = save_json(answers.cost_answers(), "case_task_91_3_costs")
    print(f1.round(3).to_string(index=False))
    print(pd.Series(costs).to_string())


if __name__ == "__main__":
    main()
