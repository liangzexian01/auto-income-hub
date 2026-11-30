"""Send daily pipeline summary and live site health check to Muse (灰焰) via relay."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "cases.json"
MCP_CONFIG_FILE = Path.home() / ".gemini" / "config" / "plugins" / "muse-connector" / "mcp_config.json"
SITE_URL = "https://liangzexian01.github.io/auto-income-hub/"


def load_relay_creds() -> tuple[str, str]:
    relay_url = os.environ.get("RELAY_URL", "").strip()
    secret = os.environ.get("MUSE_SECRET", "").strip()
    if (not relay_url or not secret) and MCP_CONFIG_FILE.exists():
        try:
            cfg = json.loads(MCP_CONFIG_FILE.read_text(encoding="utf-8"))
            env = (
                cfg.get("mcpServers", {})
                .get("muse-connector", {})
                .get("env", {})
            )
            relay_url = relay_url or str(env.get("RELAY_URL", "")).strip()
            secret = secret or str(env.get("MUSE_SECRET", "")).strip()
        except Exception:
            pass
    return (relay_url or "http://100.96.106.120:8897").rstrip("/"), secret


def check_site_alive() -> str:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        req = urllib.request.Request(SITE_URL, headers={"User-Agent": "auto-income-hub/1.0"})
        with opener.open(req, timeout=10) as resp:
            return f"HTTP {resp.status}"
    except Exception as exc:
        return f"ERROR ({exc})"


def build_report() -> str:
    site_status = check_site_alive()
    total = 0
    top3_lines: list[str] = []
    if DATA_FILE.exists():
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        cases = data.get("cases", [])
        total = len(cases)
        for idx, c in enumerate(cases[:3], start=1):
            top3_lines.append(f"{idx}. {c.get('title')} ({c.get('score_label')}) - {c.get('url')}")
    return (
        f"[Auto-Income Hub 巡检日报]\n"
        f"- 线上站点 ({SITE_URL})：{site_status}\n"
        f"- 已收录案例总数：{total}\n"
        f"- 今日 Top 3 热点：\n" + "\n".join(top3_lines)
    )


def notify() -> str:
    relay_url, secret = load_relay_creds()
    if not secret:
        return "SKIPPED: MUSE_SECRET not configured"

    report = build_report()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    body = json.dumps({"secret": secret, "message": report}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{relay_url}/muse/send",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Muse-Secret": secret,
            "User-Agent": "auto-income-hub/1.0",
        },
        method="POST",
    )
    try:
        with opener.open(req, timeout=10) as resp:
            return f"SENT ({resp.status}): {resp.read().decode('utf-8', errors='replace')}"
    except Exception as exc:
        return f"SKIPPED (relay unreachable): {exc}"


if __name__ == "__main__":
    print(notify())
