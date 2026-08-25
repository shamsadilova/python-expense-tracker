"""Entry point so the tool can be used as `python main.py ...`."""

import sys

from expenses.cli import main

if __name__ == "__main__":
    sys.exit(main())
