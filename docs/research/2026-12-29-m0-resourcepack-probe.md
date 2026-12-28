# 2026-12-29 · M0-2 资源包探针（离线部分）

> 结论先行：**离线部分 PASS**（2026-12-28 主会话补跑 `resourcepack_probe.py`：8/8 校验通过，10 个 16×16 图标 + 80×32 图标表 + 2 张物品贴图生成，`resources.zip` 7164 B，18 条目，`pack_format=15`；见 §3）。**游戏内** `world/resources.zip` 自动加载与重进存档仍**未验证**（按约束未启客户端）。原 headless 会话因 Windows 沙箱 `grantWrite` 失败无法执行命令，该历史记录保留在 §3 末。

## 1. 依据来源与成功判据

- **任务来源**：`docs/plans/2026-12-28-v4-taskboard.md` 卷零 **M0-2 资源包**（L65）与施工总则/不动碑基护栏（L35–L50、L141–L147）。
  - M0-2 判据：世界内置资源包（存档 `resources.zip`）+ 字体 bitmap provider（U+E000 起图标）+ `custom_model_data` 物品贴图；不手动装包，重进存档后图标与贴图都生效。
  - 降级：手动放 `resourcepacks/` 或服务端 `resource-pack` URL。
  - 约束：不启动 Minecraft 服务端；不碰 DSH 安装层/profile/插件；不改 `build.py`/`game.json`/`docs/plans/`；不 commit/push。
- **设计依据**：`docs/design/2026-12-28-vnext-concept.md` L111（`custom_model_data` 物品贴图）、L115（演示世界 `resources.zip`，Java 1.8+ 社区资料，M0 实测）、L170/L176（世界自带资源包自动加载待实测，降级路线）。
- **格式依据**（Minecraft Java 1.20.1）：
  - 数据包/资源包 `pack_format` 为 **15**（与项目现有 `projects/bounty-abyss/pack/pack.mcmeta` 一致）。
  - 资源包根 = `pack.mcmeta` + `assets/<namespace>/...`；字体在 `assets/minecraft/font/default.json`，bitmap provider 用 `file`、`height`、`ascent`、`chars` 指定图标表与码点网格（每行字符串对应图标表一行）。
  - 1.20.1 物品自定义贴图通过原版物品模型 `overrides` 的 `predicate.custom_model_data` 指向自定义模型；本样例覆盖 `minecraft:paper`，保留原版 `minecraft:item/paper` 作为兜底。
- **本项成功判据（离线部分）**：
  1. 样例目录含 `pack.mcmeta`（pack_format 15）、`assets/minecraft/font/default.json`（bitmap provider 严格映射 U+E000..U+E009 到 16x16 图标表）、物品模型/贴图样例。
  2. 生成约 10 个简单图标 PNG（16x16）+ 16x16 图标表（5×2 = 80×32）+ 2 张物品贴图。
  3. 所有 JSON 可被 `json` 解析；`resources.zip` 可被 `python zipfile` 读取且内容完整；图标表尺寸正确。
  4. `resources.zip` 放在样例同目录，zip 根直接是 `pack.mcmeta` + `assets/`。
  5. 报告写明 `world/resources.zip` 自动加载原理、实测步骤（游戏内标未验证）与降级方案。

## 2. 已落盘产物

脚本（含生成 + 校验，确定性 zip）：

- `projects/bounty-abyss/tools/resourcepack_probe.py`
  - 生成：`python projects/bounty-abyss/tools/resourcepack_probe.py`
  - 仅校验：`python projects/bounty-abyss/tools/resourcepack_probe.py --validate-only`
  - 生成依赖 Pillow（`python -c "import PIL"`），校验只用标准库（PNG IHDR 读尺寸 + `json` + `zipfile`）。

已落盘的静态文件（未启动脚本也可检查）：

- `projects/bounty-abyss/assets/resourcepack-probe/pack.mcmeta`（pack_format 15）
- `projects/bounty-abyss/assets/resourcepack-probe/assets/minecraft/font/default.json`
  - bitmap provider：`file=minecraft:font/probe_icons.png`，`height=16`，`ascent=8`，`chars` 两行 × 5 列 = `U+E000..U+E009`。
  - 另保留原版 `legacy_unicode` 回退 provider（`glyph_sizes.bin` + `unicode_page_%s.png`），避免覆盖 `default.json` 后普通文本失去字形回退；实机若发现原版 ASCII 字形/字重变化，再从 1.20.1 客户端 jar 的 `default.json` 合并原版 bitmap providers。
- `projects/bounty-abyss/assets/resourcepack-probe/assets/minecraft/models/item/paper.json`（`custom_model_data` 1→`probe_token`，2→`probe_blade`）
- `projects/bounty-abyss/assets/resourcepack-probe/assets/minecraft/models/item/probe_token.json`
- `projects/bounty-abyss/assets/resourcepack-probe/assets/minecraft/models/item/probe_blade.json`

脚本运行后生成（已由主会话补跑生成并校验 8/8 PASS）：

- `assets/minecraft/textures/font/probe_icons.png`（80×32 图标表）
- `assets/minecraft/textures/font/probe_icons/icon_00.png` … `icon_09.png`（10 个 16×16 简单图标：金币/火焰/盾/剑/心/眼核/卷轴/钥匙/星/骷髅）
- `assets/minecraft/textures/item/probe_token.png`、`probe_blade.png`（16×16 物品贴图）
- `resources.zip`（样例同目录；zip 根为 `pack.mcmeta` + `assets/`，排除自身与校验日志）
- `validation.txt`（校验输出留档，位于样例目录内）

## 3. 判据 → 实测 → 结论

| 判据 | 实测 | 结论 |
|---|---|---|
| 样例目录与 JSON/模型文本落盘 | headless 会话用 `write` 创建 5 个静态文件 | PASS |
| 脚本 Python/Pillow 可用性 | 主会话 `python projects/bounty-abyss/tools/resourcepack_probe.py` 跑通 | PASS |
| JSON 全部可解析 | 4 个 JSON 文件，`errors=[]` | PASS |
| 10 个图标 PNG + 图标表 80×32 + 2 物品贴图生成 | 图标 10/10 16×16，图标表 80×32，物品贴图 2 张 16×16 | PASS |
| `font/default.json` bitmap provider | `file=minecraft:font/probe_icons.png height=16 ascent=8 grid=2x5 codepoints=U+E000..U+E009` | PASS |
| `custom_model_data` 模型映射 | `overrides=[1, 2]`，`issues=[]` | PASS |
| `resources.zip` 可被 `python zipfile` 读取且内容完整 | 18 条目，`testzip=None`，`missing=[]`，`unsafe=[]`，7164 B，sha256 `8e1ed255…fd1ac4` | PASS |
| 游戏内 `resources.zip` 自动加载、重进存档图标与贴图生效 | 按约束未启动 Minecraft 服务端/客户端，未实测 | **未验证** |
| 降级方案文档（`resourcepacks/` / `resource-pack` URL） | 已在本报告 §6 写明 | PASS（文档） |

**headless 会话环境阻塞记录（历史，已由主会话绕过）**：

- 失败现象：headless 会话里所有 `pwsh` 命令在执行前报 `Error: SetNamedSecurityInfoW failed (Win32 5): grantWrite(D:\Workspace\Mcproj)`（默认权限模式为 `workspace-write`，沙箱无法给工作区授予写权限）。
- 解决：主会话在 `DSH_PERMISSION_MODE=danger-full-access` 下直接运行脚本补齐（已 PASS）；今后 headless session 启动前同样设置该环境变量。未修改 DSH profile/安装层。

## 4. `world/resources.zip` 自动加载原理

- Java 版存档根目录（与 `level.dat` 同级）放置名为 `resources.zip` 的资源包时，打开该世界会把它作为**世界级/世界内置资源包**注入客户端资源栈并默认启用，无需玩家在「选项 → 资源包」里手动选择；因此重进同一存档后仍生效，也不需要改客户端全局 `resourcepacks/`。社区资料与项目设计文档称 Java 1.8+ 支持该机制（本项目尚未 M0 实测）。
- 关键要求：
  1. `resources.zip` 的 **zip 根**必须直接是 `pack.mcmeta` + `assets/`（不能多套一层目录），否则游戏识别不到包。
  2. `pack.mcmeta` 的 `pack_format` 必须匹配 1.20.1（15）。
  3. 文件应放在**存档根**（`<world>/resources.zip`，与 `level.dat` 同级），不是 `datapacks/` 下，也不是放在服务端根目录。
  4. 资源包会覆盖同名原版资源：本样例覆盖了 `assets/minecraft/font/default.json` 与 `assets/minecraft/models/item/paper.json`，因此只应在探针/演示世界使用。
- 本样例的加载链路：
  - 字体：`default.json` 的 bitmap provider 读取 `minecraft:font/probe_icons.png`，按 `chars` 两行五列把 `U+E000..U+E009` 映射到 80×32 图标表的 10 个 16×16 单元格。
  - 物品：`minecraft:paper` 基础模型命中 `overrides`（`custom_model_data` 1/2），切到 `probe_token` / `probe_blade` 模型，分别读取 `minecraft:item/probe_token.png` / `probe_blade.png`。
- 注意：本报告未验证 1.20.1 客户端/服务端对该存档内 `resources.zip` 的实际日志与画面表现；专用服务端若需自动下发，优先用 `server.properties` 的 `resource-pack` URL（见 §7）。

## 5. 游戏内实测步骤（第 1 步已执行；游戏内未执行，**未验证**）

> 约束要求 headless 会话不启动任何 Minecraft 服务端；以下第 2–6 步交由主会话/真人客户端执行，结果需回填本表。

1. 生成并校验（**已由主会话执行：8/8 PASS**；复跑命令如下）：
   ```powershell
   python -c "import PIL; print(PIL.__version__)"
   python projects/bounty-abyss/tools/resourcepack_probe.py
   python projects/bounty-abyss/tools/resourcepack_probe.py --validate-only
   ```
   实测输出：`SUMMARY 8/8 PASS`、`resources.zip bytes=7164`、`RESULT PASS`。
2. 选一个不重要的测试存档（建议先备份 `world/`，不要在正式存档上首次验证），把 `projects/bounty-abyss/assets/resourcepack-probe/resources.zip` 复制为 `<world>/resources.zip`（与 `level.dat` 同级）。
3. 启动 Java 1.20.1 客户端打开该存档；**不要**在「选项 → 资源包」中手动启用任何包，确认资源包列表里该世界包已自动生效（可在 `logs/latest.log` 查资源包加载记录，具体行以实机为准）。
4. 在游戏内执行（OP/单人）：
   - 图标：`/tellraw @s {"text":"\ue000\ue001\ue002\ue003\ue004\ue005\ue006\ue007\ue008\ue009"}`，应显示 10 个不同图标。
   - 物品 1：`/give @s minecraft:paper{CustomModelData:1,display:{Name:'{"text":"Probe Token"}'}} 1`，应为青色令牌贴图。
   - 物品 2：`/give @s minecraft:paper{CustomModelData:2,display:{Name:'{"text":"Probe Blade"}'}} 1`，应为剑刃贴图。
   - 兜底：`/give @s minecraft:paper 1`，应仍为原版纸贴图；普通聊天/命令文字应仍可读。
5. 退出存档并重新进入，再重复第 4 步，确认图标与贴图仍生效（判据「不手动装包，重进存档后仍生效」）。
6. 留证：客户端截图（图标行 + 3 个物品）+ `logs/latest.log` 相关行 + 回填本报告 §3 结论为 PASS/FAIL；若失败，记录是 `default.json` 被拒绝、贴图未命中还是 `resources.zip` 未被识别。

## 6. 降级方案

### 6.1 手动放 `resourcepacks/`（每个客户端一次）

- 将 `assets/resourcepack-probe/resources.zip` 复制/重命名为客户端目录下的 `resourcepacks/bounty-abyss-probe.zip`（或解压为 `resourcepacks/bounty-abyss-probe/` 文件夹，保持 `pack.mcmeta` 在顶层）。
- 启动客户端 → 选项 → 资源包 → 启用 `Bounty Abyss M0-2 Resource Pack Probe` → 应用/重载。
- 适用：单人/小范围测试、世界内置包机制不可用时的兜底；缺点：每个客户端需手动装一次，无法随存档自动分发。
- 路径提示：原版启动器通常在 `%APPDATA%\.minecraft\resourcepacks\`；若使用版本隔离/第三方启动器，以其实际游戏目录为准。

### 6.2 服务端 `resource-pack` URL

- 把 `resources.zip` 放到能被客户端访问的本地 HTTP(S) 静态服务（如内网/本机地址），确保客户端可访问该 URL。
- 在服务端 `server.properties` 增加/修改：
  ```properties
  resource-pack=http://<host>:<port>/bounty-abyss-probe.zip
  resource-pack-sha1=<zip 的 SHA-1 十六进制>
  require-resource-pack=false
  ```
  SHA-1 可用 Python 计算：
  ```powershell
  python -c "import hashlib,pathlib; print(hashlib.sha1(pathlib.Path(r'projects/bounty-abyss/assets/resourcepack-probe/resources.zip').read_bytes()).hexdigest())"
  ```
- 玩家进服时客户端会提示下载资源包并启用；`require-resource-pack=true` 可强制，但建议探针阶段保持 `false`，避免客户端拒绝后无法进入。
- 适用：多人/专用服务端统一分发；仍需重启服务端使配置生效（本会话按约束未启动/修改服务端）。

## 7. 遗留问题

1. ~~headless 会话权限阻塞~~（已解决：主会话补跑脚本，8/8 PASS）。
2. ~~脚本未经实测~~（已实测通过）。
3. 资源包 `default.json` 仅保留 bitmap 探针 + 原版 `legacy_unicode` 回退；实机需确认普通文字仍可读，必要时从 1.20.1 客户端 jar 合并原版 bitmap providers。
4. 世界内 `resources.zip` 自动加载、重进后持久生效、图标/`custom_model_data` 画面效果均为**未验证**，需按 §5 由真人客户端实测并回填。
