"""Offline estimate of weekly routine effort; not measured token usage."""
import argparse
import json
import math
from pathlib import Path

def score(rows):
    if not isinstance(rows, list):
        raise ValueError("Expected a JSON array")
    result = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each routine must be an object")
        name, runs, effort = row.get("name"), row.get("runs_per_week"), row.get("effort_per_run")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Routine needs a name")
        if type(runs) not in (int, float) or not math.isfinite(runs) or runs < 0:
            raise ValueError("runs_per_week must be finite and nonnegative")
        if type(effort) is not int or not 1 <= effort <= 10:
            raise ValueError("effort_per_run must be an integer from 1 to 10")
        weekly = runs * effort
        if not math.isfinite(weekly):
            raise ValueError("Weekly score exceeds numeric range")
        result.append((name.strip(), weekly))
    return sorted(result, key=lambda x: -x[1])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        rows = score(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    for name, points in rows:
        print(f"{points:8.2f}  {name}")
    print(f"{sum(points for _, points in rows):8.2f}  TOTAL (estimated effort points/week)")

if __name__ == "__main__":
    main()
