#!/usr/bin/env python3
"""生成器离线测试：不依赖 Minecraft 服务端。"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build as builder  # noqa: E402


def load_config() -> dict:
    return json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))


def pack_files(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


class BuildTests(unittest.TestCase):
    def test_probabilities_sum_to_one_and_fallback_has_mass(self) -> None:
        config = load_config()
        probs = builder.probabilities(config)
        self.assertEqual(set(probs), {t["id"] for t in config["targets"]})
        self.assertAlmostEqual(sum(probs.values()), 1.0, places=9)
        self.assertGreater(probs[config["fallback_id"]], 0.0)
        # 当前配置的调参目标：普通各 14%、进阶各 7%、高危各 4.5%、传说 3%，余下 4% 落入僵尸。
        self.assertAlmostEqual(probs[2], 0.14, places=6)
        self.assertAlmostEqual(probs[5], 0.07, places=6)
        self.assertAlmostEqual(probs[9], 0.045, places=6)
        self.assertAlmostEqual(probs[11], 0.03, places=6)
        self.assertAlmostEqual(probs[1], 0.18, places=6)

    def test_committed_pack_matches_generator(self) -> None:
        config = load_config()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "pack"
            summary = builder.build(config, out)
            self.assertEqual(summary["functions"], 35)
            self.assertEqual(summary["predicates"], 11)
            self.assertEqual(summary["json_files"], 14)
            self.assertEqual(pack_files(out), pack_files(ROOT / "pack"),
                             "pack/ 与 build.py 输出不一致：请重新运行 python tools/build.py 并提交")

    def test_objective_names_fit_scoreboard_limit(self) -> None:
        config = load_config()
        names = [t["kill_objective"] for t in config["targets"]]
        self.assertTrue(all(len(n) <= 16 for n in names), names)
        self.assertEqual(len(names), len(set(names)))

    def test_long_objective_name_is_rejected(self) -> None:
        config = copy.deepcopy(load_config())
        config["targets"][0]["kill_objective"] = "bounty_k_too_long_x"
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                builder.build(config, Path(tmp) / "pack")

    def test_custom_namespace_has_no_hardcoded_function_calls(self) -> None:
        config = copy.deepcopy(load_config())
        config["namespace"] = "bounty2"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "pack"
            builder.build(config, out)
            for path in out.rglob("*.mcfunction"):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("function bounty:", text, path.name)
                self.assertNotIn("predicate bounty:", text, path.name)
            self.assertTrue((out / "data/bounty2/functions/tick.mcfunction").is_file())
            self.assertTrue((out / "data/bounty2/predicates/roll/1.json").is_file())

    def test_generated_load_uses_short_entity_ids(self) -> None:
        # 1.20.1 函数文件里带 minecraft: 命名空间的 killed 条件会解析失败。
        load = (ROOT / "pack/data/bounty/functions/load.mcfunction").read_text(encoding="utf-8")
        self.assertIn("minecraft.killed:zombie", load)
        self.assertNotIn("minecraft.killed:minecraft.zombie", load)
        self.assertIn("modify bounty_points displayname", load)
        self.assertNotIn("modify bounty_points displayName", load)


if __name__ == "__main__":
    unittest.main()
