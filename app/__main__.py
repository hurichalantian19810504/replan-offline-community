"""Run with python -m app INPUT.json or pipe JSON into python -m app -."""
import argparse
import json
from pathlib import Path
import sys

from app.budget import plan
from app.inputs import LIMIT, parse


def main():
    parser = argparse.ArgumentParser(description="Choose tasks inside a time budget.")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("input", nargs="?", help="UTF-8 JSON file, or - for standard input")
    choice.add_argument("--serve", action="store_true", help="Serve the editor on loopback")
    choice.add_argument("--open", action="store_true", help="Serve and open the editor")
    args = parser.parse_args()
    if args.serve or args.open:
        from app.web import run
        return run(args.open)
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(LIMIT + 1)
        else:
            with Path(args.input).open("rb") as stream:
                raw = stream.read(LIMIT + 1)
        result = plan(parse(raw))
    except OSError:
        parser.error("Cannot read the selected input file")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
