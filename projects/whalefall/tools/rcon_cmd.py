"""鲸落测试用 RCON 小工具（复用 tools/bot-e2e/rcon.py）。

用法：
  python projects/whalefall/tools/rcon_cmd.py --port 25578 --password whalefallrcon "reload" "datapack list"
密码也可用环境变量 RCON_PASSWORD 传入。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "bot-e2e"))
from rcon import Rcon  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=25578)
    ap.add_argument("--password", default=os.environ.get("RCON_PASSWORD", "whalefallrcon"))
    ap.add_argument("--timeout", type=float, default=8.0)
    ap.add_argument("cmds", nargs="+")
    args = ap.parse_args()
    r = Rcon(args.host, args.port, args.password, args.timeout)
    try:
        for c in args.cmds:
            print(f"> {c}")
            print(r.cmd(c))
    finally:
        r.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
