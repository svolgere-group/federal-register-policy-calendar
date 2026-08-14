import argparse
import json
from pathlib import Path

from .core import calendar, fetch, report, save


def main(argv=None):
    p = argparse.ArgumentParser(description="Read-only Federal Register policy calendar")
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("check")
    c.add_argument("--config", type=Path, required=True)
    c.add_argument("--store", type=Path, required=True)
    r = s.add_parser("report")
    r.add_argument("--store", type=Path, required=True)
    r.add_argument("--output", type=Path, required=True)
    i = s.add_parser("calendar")
    i.add_argument("--store", type=Path, required=True)
    i.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    if a.cmd == "check":
        for q in json.loads(a.config.read_text())["queries"]:
            if q.get("enabled", True):
                print(
                    json.dumps(
                        save(
                            a.store,
                            q["id"],
                            fetch(q["term"], q.get("types", ["PRORULE"]), q.get("per_page", 50)),
                        ),
                        sort_keys=True,
                    )
                )
    else:
        a.output.write_text((report(a.store) + "\n") if a.cmd == "report" else calendar(a.store))
        print(f"Wrote {a.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
