# V4 切片 2 打包记录（2026-12-29）

> 范围：`projects/bounty-abyss/tools/make_slice.py`、`tests/test_slice.py`、`dist/bounty-abyss-v4.0.0-slice.2.zip`、`.github/workflows/ci.yml`。
> 目的：把切片 1（`4.0.0-slice.1`，700 条目）升级为切片 2（`4.0.0-slice.2`）：加入 M1-5 + B2 碑林后的数据包，重写试玩 README，并保持确定性可复现。

## 1. 改了什么

| 位置 | 改动 |
|---|---|
| `tools/make_slice.py` | `SLICE_VERSION="4.0.0-slice.2"`、`SLICE_TAG="v4.0.0-slice.2"`、`SLICE_NAME="V4 世界化切片 2 · 碑林"`；README 块整体重写（安装、操作速查加读碑、B2 碑林玩法/题名 11 类、静默/回绕/持久、已知限制、文件与校验、版本关系） |
| `tests/test_slice.py` | 常量改 slice.2 / 新名；`README_MUST` 追加 15 条 B2 关键串（营地碑林/十二块碑/右键碑身/`/trigger ab_read set 1`/最近的碑/题名/正文/终章/未竟/自去/无字/碑林记下了这一局/上一局没有走到尽头/静默/持久）；docstring 改 slice.2 + B2；跨工具链语义比对逻辑不变 |
| `.github/workflows/ci.yml` | V4 步骤改 `--out dist-check/bounty-abyss-v4.0.0-slice.2.zip`；新增 `test_stele.py`、`test_stele_pool.py`、`test_stele_ingame.py`；注释更新 |
| `dist/` | 新增 `bounty-abyss-v4.0.0-slice.2.zip`；`slice.1` 及其它旧 zip 保留、未改动 |

未改：`tools/package.py`（V3 稳定版打包）、切片 1 的 `dist/bounty-abyss-v4.0.0-slice.1.zip`（保留对照，不再单独 tag）。

## 2. 构建结果

```
python projects/bounty-abyss/tools/make_slice.py
packaged 770 entries (datapack=767, resourcepack=1, readme=1, manifest=1), 1104052 bytes
sha256: 391e8eb5fbe79f17769364188f8e8620a73418e89022eb89299a0970b600e40e
out: .../dist/bounty-abyss-v4.0.0-slice.2.zip
```

- datapack 767 文件 = `build.py` 自报 757 文件 + 10 个房间 `.nbt`（`gen_world.py` 产物，build 不计入 files 计数）。
- 相比切片 1（700 条目 / 1,034,094 B）：+70 条目、+69,958 B，全部来自 B2 的函数/谓词/进度与 pack 变更。
- 两次连续构建字节一致（`test_slice.py` 校验）；`slice-manifest.json` 内 `slice=v4.0.0-slice.2`、`version=4.0.0-slice.2`、`name=V4 世界化切片 2 · 碑林`，`base` 仍是 `game.json` 的 `release V3 / 3.0.0 / pack_format 15`（切片身份只体现在包/清单/文档，游戏加载仍为 V3 规则）。
- **重建记录**：首次打包（03:55）sha 为 `8052ee84…`；随后把 worktree 的 HUD 对齐 main 的修复（`build.py` `holder()` 裸名、无引号无空格；`pack/data/abyss/functions/hud/*` 重建）→ 切片包重建为 `391e8eb5…`，旧 sha 作废。切片 2 因此与 main 的 HUD 修复一致（侧栏不再带引号）。

## 3. 校验

`python projects/bounty-abyss/tests/test_slice.py` → **54 PASS / 0 FAIL**（`SLICE: bounty-abyss-v4.0.0-slice.2.zip | 1104052 B | 770 entries`）。覆盖：两次构建字节一致、zip 条目/元数据、layout、datapack 条目与 pack 逐字节一致、资源包 20 条目 707,984 B、README 必需串（含 B2）、manifest 重算、旧 zip 未动、错误路径。

## 4. 兼容/注意

- 切片 2 的数据包包含 B2 全部函数；加载消息仍是 `悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1`；`ab_help` 新增第 11 条碑林说明。
- 现有切片 1 存档升级到切片 2：替换 `datapacks/bounty_abyss` 即可；营地碑位是新增方块/实体（`world/setup` 与 `load` 重绘），旧存档无 `ab_stele` 分数时按 0 处理、load 初始化后为空碑林；`/function abyss:world/setup` 可重建。
- CI 只跑离线；`e2e_b2.py`/`e2e_v4.py` 需探针服，不进 CI。
- 合并与发布：`v4-b2-camp-stele` 合入 main（`8ba5603`，无冲突）；收口 `ed7e096`（B2 池测试的入库字节比较忽略检出 CRLF，Linux CI 与 Windows 均通过）；push main 后 CI run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065) → `success`（2026-12-28T20:17:01Z）；tag `v4.0.0-slice.2`。
