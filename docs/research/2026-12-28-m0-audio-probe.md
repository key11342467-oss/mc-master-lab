# 2026-12-28 · M0-3 音频探针（纯 Python 合成 BGM + SFX）

> 结论先行：**离线合成与自动检查 PASS**——5/5 BGM（30–60 s、44.1 kHz 立体声、峰值 0.8259–0.8755、首尾 10 ms 能量差 0.18–2.19 dB、接缝跳变 0.0160–0.0351）+ 10/10 SFX（≤2 s、44.1 kHz 单声道、峰值 0.6377–0.9115），20 个 OGG 共 3,616,483 B（3.45 MB）；**资源包加载与游戏内 `/playsound` 播放未验证**（按约束未启动 Minecraft）。

## 1. 依据来源与成功判据

- **任务来源**：M0-3 技术探针（lead 派发，2026-12-28）：验证「用 Python 纯代码合成 5 首可无缝循环 OGG BGM + 10 个 SFX」是否可行，为 V4 游戏音频铺路。
- **约束**：不启动 Minecraft 服务端；不碰 DSH 安装层/profile/插件；不改 `build.py`/`game.json`/`docs/plans/`；不 commit/push。
- **先找轮子**：`node D:\Workspace\tools\find-wheel.mjs soundfile` 未命中本地轮子；官方/社区无仓库内可复用的程序化音频工具。
  - `自研理由:` 仓库无现成 BGM/SFX 生成器；用 numpy 合成 + soundfile 写 OGG Vorbis 可完全离线、可复现、无需外部素材与版权审批。
- **依赖环境**：DSH 捆绑 Python 3.12.14（自带 numpy 2.3.5）无 soundfile；已 `python -m pip install --target "%TEMP%\m0-audio-deps" soundfile` 安装 soundfile 0.14.0（libsndfile 1.2.2），目录在 `D:\Temp\m0-audio-deps`（未改 DSH 层）。
- **本项成功判据（离线部分）**：
  1. 写出 `tools/synth_audio.py`，仅用 numpy + soundfile 合成 5 首 30–60 s 的 OGG BGM + 10 个 ≤2 s 的 OGG SFX。
  2. BGM 每首含和弦进行 + 旋律/节奏层；音量正常不削波（峰值 < 0.95）。
  3. BGM 无缝循环：首尾波形/包络连续（首尾 10 ms RMS 能量差 ≤ 3 dB；接缝跳变 ≤ 文件内相邻样本差 99.9 分位且 ≤ 0.05 绝对）。
  4. SFX：存在、OggS 魔数、时长 ≤ 2 s、44.1 kHz、峰值 < 0.95。
  5. 检查结果打印并写入文件；报告落盘 `docs/research/2026-12-28-m0-audio-probe.md`，含接入方式与降级方案；游戏内播放标未验证。

## 2. 产物与复现

- **脚本**：`projects/bounty-abyss/tools/synth_audio.py`（单文件，约 1125 行；合成 + 检查 + 报告生成；`--out` / `--seed`(默认 20261228) / `--only all|bgm|sfx` / `--skip-render`）。
  - 运行环境：DSH 捆绑 Python（`C:\Users\15841\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`）。脚本自动把 `%TEMP%\m0-audio-deps`（或环境变量 `M0_AUDIO_DEPS` 指向的目录）追加进 `sys.path`；换机复现需先执行 `python -m pip install --target "%TEMP%\m0-audio-deps" soundfile`。
  - 运行命令：`python projects/bounty-abyss/tools/synth_audio.py`，退出码 0，全量合成耗时约 30–40 s。
- **生成产物**（`projects/bounty-abyss/assets/audio-probe/`）：
  - 5 个 BGM OGG：`bgm_camp.ogg`、`bgm_act1.ogg`、`bgm_act2.ogg`、`bgm_act3.ogg`、`bgm_boss.ogg`（均 44100 Hz、立体声）。
  - 10 个 SFX OGG：`sfx_card_pick.ogg`、`sfx_door_open.ogg`、`sfx_hit.ogg`、`sfx_hurt.ogg`、`sfx_coin.ogg`、`sfx_relic.ogg`、`sfx_death.ogg`、`sfx_victory.ogg`、`sfx_event.ogg`、`sfx_shop.ogg`（均 44100 Hz、单声道）。
  - 自动检查报告：`audio_probe_checks.md`、`audio_probe_checks.json`。
- **合成设计**：
  - BGM 用环形缓冲区（事件下标 `mod N` 写入，尾音/鼓/混响自动绕回开头）+ FFT 圆周卷积混响，产物在数学上严格 N 样本周期；每首峰值预归一化到 0.86（给 Vorbis 编码过冲留余量）。
  - 每首包含 pad 和弦铺底 + 贝斯 + 琶音 + 主旋律 + 鼓组 + 混响（营地曲为轻鼓点，战斗曲逐步加密，首领曲加入 16 分音符攻势与加洛普贝斯）。
  - 循环点：合成/归一后再对整段做圆周位移 `0.1875 拍`（`np.roll`），把切点从"小节线下拍起音"挪到十六分音符间隙，使切点两侧 10 ms 都不含鼓/贝斯/主旋律的瞬态起音；圆周位移不改变周期性。
  - SFX：10 个独立合成函数（扫频、FM 钟声、噪声包络、琶音等），首尾淡入淡出，峰值 0.85/0.86。
  - 种子：全局 seed 20261228，每次调用使用 `default_rng(seed + 固定偏移)`；同一环境重复运行，**解码后的 PCM 逐样本一致（15/15 文件 maxdiff = 0）**；但 OGG 文件字节不同（Ogg 页流序列号 offset 14–17 每次随机 + 页 CRC 随之变化），即"音频确定性、容器非字节确定性"。

## 3. 判据 → 实测 → 结论

| 判据 | 实测 | 结论 |
|---|---|---|
| 脚本仅用 numpy + soundfile 合成 5 BGM + 10 SFX | `synth_audio.py` 跑通，退出码 0；实际 5 + 10 个 OGG | PASS |
| BGM 时长 30–60 s、采样率 44100、OggS、峰值 < 0.95 | 时长 41.143–53.333 s；全部 44100 Hz；峰值 0.8259–0.8755；文件头 `OggS` | PASS（5/5） |
| BGM 和弦进行 + 旋律/节奏层 | 每首有 chord progression + pad/bass/arp/lead/drums 各层（见 §2 设计） | PASS |
| BGM 首尾 10 ms 能量差 ≤ 3 dB | 0.18–2.19 dB（见下表） | PASS（5/5） |
| BGM 循环接缝连续：seam_step ≤ diff p99.9 且 ≤ 0.05 | seam_step 0.0160–0.0351；diff p99.9 0.0570–0.2337 | PASS（5/5） |
| SFX 数量 10、时长 ≤ 2 s、峰值 < 0.95 | 10/10，时长 0.280–1.800 s，峰值 0.6377–0.9115 | PASS（10/10） |
| 检查结果打印 + 写入文件 | 终端打印表格与汇总；写 `audio_probe_checks.md` / `.json` | PASS |
| 报告含依据、判据→实测→结论、sounds.json 接入、降级方案 | 本文件 §1–§6 | PASS（文档） |
| seed 确定性 | 同 seed 重跑：解码 PCM 15/15 完全一致；OGG 容器字节因流序列号不同 | PASS（PCM 确定性） |
| 游戏内资源包加载、`/playsound abyss:...` 播放、无缝听感 | 按约束未启动 Minecraft 服务端/客户端，未实测 | **未验证** |

### 3.1 BGM 实测明细

| 文件 | 主题 | BPM / 小节 / 调 | 时长 s | 声道 | 峰值 | RMS dBFS | 首尾10ms能量差 dB | 接缝跳变 | 判定 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| bgm_camp.ogg | 营地 | 72 / 16 / D 大调 | 53.333 | 2 | 0.8488 | -14.78 | 1.74 | 0.0297 | PASS |
| bgm_act1.ogg | 第一幕战斗 | 132 / 24 / A 小调 | 43.636 | 2 | 0.8286 | -15.45 | 1.26 | 0.0193 | PASS |
| bgm_act2.ogg | 第二幕战斗 | 140 / 24 / D 小调 | 41.143 | 2 | 0.8755 | -15.82 | 1.18 | 0.0205 | PASS |
| bgm_act3.ogg | 第三幕战斗 | 150 / 28 / E 小调 | 44.800 | 2 | 0.8259 | -16.08 | 0.18 | 0.0351 | PASS |
| bgm_boss.ogg | 首领战 | 160 / 32 / C 和声小调 | 48.000 | 2 | 0.8484 | -15.39 | 2.19 | 0.0160 | PASS |

**首轮 FAIL 与修复记录**：首轮切点就在下拍（0 样本处），act1/2/3/boss 的首尾 10 ms 能量差为 6.26 / 6.22 / 10.24 / 5.69 dB → 4/5 FAIL（原因：首 10 ms 内 kick+bass+lead+arp 同时起音，而末 10 ms 短音均已衰减、只剩 pad；camp 因无军鼓/重下拍首轮 0.44 dB PASS）。加入"圆周位移 0.1875 拍"后全部 ≤ 2.19 dB，BGM 5/5 PASS。注意：该处理只移动循环切点，不改变周期信号本身；循环的无缝性来自"合成即严格周期 + 混响循环卷积"。

### 3.2 SFX 实测明细

| 文件 | 用途 | 时长 s | 声道 | 峰值 | RMS dBFS | 判定 |
|---|---|---:|---:|---:|---:|---|
| sfx_card_pick.ogg | 选牌 | 0.380 | 1 | 0.9115 | -18.53 | PASS |
| sfx_door_open.ogg | 开门 | 1.300 | 1 | 0.7349 | -16.71 | PASS |
| sfx_hit.ogg | 命中 | 0.280 | 1 | 0.7785 | -21.02 | PASS |
| sfx_hurt.ogg | 受伤 | 0.500 | 1 | 0.6377 | -20.29 | PASS |
| sfx_coin.ogg | 金币 | 0.550 | 1 | 0.8477 | -15.61 | PASS |
| sfx_relic.ogg | 遗物获得 | 1.600 | 1 | 0.8107 | -15.16 | PASS |
| sfx_death.ogg | 死亡 | 1.750 | 1 | 0.8267 | -15.67 | PASS |
| sfx_victory.ogg | 胜利 | 1.800 | 1 | 0.8512 | -15.23 | PASS |
| sfx_event.ogg | 事件 | 0.950 | 1 | 0.8495 | -13.05 | PASS |
| sfx_shop.ogg | 商店购买 | 0.700 | 1 | 0.7347 | -17.37 | PASS |

- **总计**：20 个 OGG，3,616,483 B（3.45 MB）；BGM 总时长 230.912 s，SFX 总时长 9.81 s。自动检查总判定 **PASS**（`audio_probe_checks.md` 汇总区）。
- **踩坑记录**：soundfile 0.14.0 对 40 s 级立体声 float64 一次性 `sf.write(..., format='OGG', subtype='VORBIS')` 会触发 `Windows fatal exception: stack overflow`（崩溃在 `sf_writef_double`）；改为按 8192 帧分块 `SoundFile.write` 后稳定写入（离线合成耗时主要在前面的 numpy 合成，写盘约 0.6 s/首）。
- **检查局限**：首尾 10 ms 能量差 + 接缝样本跳变是离线数值判据，不等于人耳听感；Vorbis 有损编码后接缝样本不严格相等（故用跳变与文件内 diff 分位比较），首次播放起音、长时循环的听感与客户端重采样仍需实机确认（见 §7）。

## 4. 后续在资源包中的接入方式（sounds.json 思路）

- **目录**（建议放独立资源包根，或与数据包同目录但分别作为资源包/数据包加载）：

```text
<资源包根>/
  pack.mcmeta                    # pack_format 15（1.20.1）
  assets/
    abyss/
      sounds.json
      sounds/
        bgm/bgm_camp.ogg ... bgm_boss.ogg
        sfx/sfx_card_pick.ogg ... sfx_shop.ogg
```

- **`assets/abyss/sounds.json` 示例**（事件名可自定义；`stream: true` 让长 BGM 流式读取；`category` 决定音量滑块分组）：

```json
{
  "bgm.camp": {
    "category": "music",
    "sounds": [{ "name": "abyss:bgm/bgm_camp", "stream": true, "volume": 0.4 }]
  },
  "bgm.act1": {
    "category": "music",
    "sounds": [{ "name": "abyss:bgm/bgm_act1", "stream": true, "volume": 0.4 }]
  },
  "sfx.hit": {
    "category": "master",
    "sounds": [{ "name": "abyss:sfx/sfx_hit", "volume": 0.8 }]
  },
  "sfx.coin": {
    "category": "master",
    "sounds": [{ "name": "abyss:sfx/sfx_coin", "volume": 0.8 }]
  }
}
```

其余 3 首 BGM 与 9 个 SFX 按同一模式补条目（sound 名 `abyss:bgm/<key>` / `abyss:sfx/<key>`，不带 `.ogg` 后缀）。

- **命令示例**：`playsound abyss:bgm.camp music @s ~ ~ ~ 1 1`（BGM）、`playsound abyss:sfx.hit master @s ~ ~ ~ 0.8 1.0`（SFX）。资源包需由客户端加载：可参考 M0-2 的 `world/resources.zip`（存档根，zip 根为 `pack.mcmeta`+`assets/`）或服务端 `resource-pack` 下发；`assets/` 放在数据包目录不会自动当资源包生效，需单独作为资源包提供。
- **接入位置**：主会话后续可在 `projects/bounty-abyss/tools/build.py` 的现有 24 处 `playsound minecraft:...` 中，把对应事件的音效名替换为 `abyss:sfx.*`（素材映射：选牌/商店/金币/胜利/事件等与现有 ui/coin/levelup 事件近似对应），BGM 则新增按幕/营地的播放触发（当前仓库无 BGM 指令）。本探针未改 `build.py`。
- **循环播放注意（需实机验证）**：
  - 1.20.1 的 `sounds.json` 没有官方"循环"字段，`stream: true` 只影响流式读取，不会自动循环；`/playsound` 也是单次播放、无 `loop` 参数。
  - 因此本探针的"无缝循环"资产在数据包层只能做到：定时重触发同一 `playsound`（tick 粒度 50 ms；5 首 BGM 时长均不是 50 ms 整数倍，会存在相位/间隙误差，非样本级无缝）；若后续要真无缝循环，需客户端侧持续播放能力（如替换原版 music 曲目/自定义客户端/播放器），或接受"播完一次后重触发"的近似循环。上述均为**未验证**方案。
  - 音量：BGM 建议 `music` 类目 + sounds.json `volume` 约 0.4，SFX `master` 约 0.8；实际以实机听感为准。
- 其他可选项：`pitch`/`weight`（多 take 随机）与 `attenuation_distance` 可按需要补充；本探针每个事件只有一个 take。

## 5. 降级方案

1. **最小改动**：只把 10 个 SFX 接入资源包（体量 < 130 KB、时长 ≤1.8 s），BGM 暂沿用原版音乐/现有 `playsound`（当前 `build.py` 全部用原版事件，不依赖资源包）。
2. **BGM 加载失败/不想加资源包**：BGM 用原版 `music.game`/`music.menu` 或现有事件播放，玩法不受影响；营地/各幕音乐用不同原版曲目或静音替代。合成的 5 首 OGG 仍留档在 `assets/audio-probe/`，后续可直接搬入资源包。
3. **音频合成环境缺失**（soundfile 不可用）：产物已在仓库留档，直接复用 20 个 OGG；只有需要重新生成时才需按 §2 安装 soundfile（临时目录），不影响游戏运行（运行期不需要 Python）。
4. **资源包体积超限/加载慢**：只打包 SFX；BGM 改用更短（≤30 s）或更低码率版本，或直接用现成 CC0 音乐（需人工审核版权与再利用条款，本探针未引入任何外部素材）。
5. **极端情况**：完全退回原版音效事件（`ui.button.click`、`entity.experience_orb.pickup`、`item.trident.thunder`、`entity.wither.death` 等，仓库现有 build.py 已在用），零资源包依赖。

## 6. 遗留问题 / 待实机验证

- 游戏内实际加载（`world/resources.zip` 或服务端 resource-pack）与 `/playsound abyss:...` 成功播放、循环边界听感：**未验证**（按约束未启服）。建议启服/客户端后按 §4 的结构试播 1 首 BGM + 1 个 SFX，并检查客户端日志有无 `Unable to play unknown soundEvent` 或资源包解析错误。
- 循环：数据包 tick 级重触发无法做到样本级无缝（见 §4），真无缝是否需要在客户端侧解决待主会话决定。
- soundfile 装在 `%TEMP%\m0-audio-deps`（临时目录，可能被清理）；若要长期一键复现，建议主会话决定是否把依赖安装目录/预生成产物纳入构建流程（本探针未改既有脚本与目录）。
- `build.py` 的 24 处原版音效未替换、`sounds.json` 未实际加入资源包、未生成资源包 zip：属于后续接入工作，本探针仅给思路与示例。
- 离线检查不含人耳听感；如要提升音乐质量（更丰富的编曲/母带/响度统一），可在当前脚本上迭代。
