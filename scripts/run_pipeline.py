"""Run the full Auto-Income Hub pipeline and record execution logs."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPTS_DIR.parent
LOG_FILE = BASE_DIR / "logs" / "pipeline.log"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_site
import fetch_cases
import notify_muse


def append_log(message: str) -> None:
    """Append a timestamped line to logs/pipeline.log."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts}] {message}\n")


def main() -> int:
    """Execute fetch_cases followed by build_site and log results."""
    try:
        fetch_res = fetch_cases.fetch_and_save()
        build_res = build_site.build_all()
        notify_res = notify_muse.notify()
        warn_str = f" warnings={len(fetch_res['errors'])}" if fetch_res["errors"] else ""
        msg = (
            f"SUCCESS total={fetch_res['total']} new={fetch_res['new_count']} "
            f"hn={fetch_res['hn_count']} gh={fetch_res['gh_count']}{warn_str} "
            f"html={build_res['html_path']} posts={build_res['posts_path']} muse={notify_res}"
        )
        append_log(msg)
        print(msg)
        for err in fetch_res["errors"]:
            append_log(f"WARN {err}")
            print(f"WARN: {err}")
        return 0
    except Exception as exc:
        err_msg = f"FAILED {type(exc).__name__}: {exc}"
        append_log(err_msg)
        print(err_msg, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
