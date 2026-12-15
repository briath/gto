from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--input_file", required=True)
    parser.add_argument("-r", "--resource_dir")
    parser.add_argument("-m", "--mode", default="holdem")
    args = parser.parse_args()

    input_text = Path(args.input_file).read_text(encoding="utf-8")
    if "start_solve" not in input_text:
        return 2

    Path("result.json").write_text(
        json.dumps(
            {
                "actions": [
                    {
                        "action_type": "bet",
                        "amount": 2.145,
                        "label": "Bet 33% pot",
                        "ev_bb": 0.42,
                        "frequency_percent": 61.0,
                    },
                    {
                        "action_type": "check",
                        "amount": 0,
                        "label": "Check",
                        "ev_bb": 0.18,
                        "frequency_percent": 39.0,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    print("fake texas solver completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
