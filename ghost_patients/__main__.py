"""python -m ghost_patients patients.csv [more.csv ...] [--source]

--source also asks six questions about where the table came from, and rates the risk of using it."""

import sys

import pandas as pd

from .report import inspect, text_report, verdict
from .source import ask


def main(paths: list[str]) -> int:
    source = "--source" in paths
    paths = [p for p in paths if p != "--source"]
    if not paths:
        print(__doc__)
        return 2
    for path in paths:
        table = pd.read_csv(path, sep=None, engine="python")
        print(text_report(path, table), end="\n\n")
        if source:
            print(ask(verdict(inspect(table), len(table))), end="\n\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
