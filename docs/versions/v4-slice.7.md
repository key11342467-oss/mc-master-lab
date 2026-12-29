# V4 鍒囩墖 7 路 瑁傜紳鍥炲粖锛?.0.0-slice.7锛?
> 鐘舵€侊細**绂荤嚎宸查獙璇?*锛堝叏閲忕绾挎祴璇曞叏缁?+ 璇枡 1,016 鏉￠浂杩濊 + pack 895 鍑芥暟 / 1,021 鏂囦欢 + 鍒囩墖鍖呴噸寤轰竴鑷达級锛?*B8 鏂板閮ㄥ垎鏈仛瀹炴満楠屾敹**锛堣彍鍗?鏁屾疆/浜嬩欢/鍟嗗簵杩斿洖鎴樻枟鐨勫疄鏈烘祦绋嬫湭璺戯紱鍒囩墖 6 鐨勫疄鏈哄洖褰掕褰曡 `v4-slice.6.md`锛壜?2026-12-29锛圓sia/Shanghai锛壜?Minecraft Java 1.20.1 路 鏁版嵁鍖?`pack_format 15`
> 鏃ユ湡锛?026-12-29 路 鍩虹嚎锛歚v4.0.0-slice.6`锛坄3108934`锛夆啋 鏈垏鐗?路 鐩爣锛?*B8 瑁傜紳鍥炲粖**锛堝矓璺湭閫夌殑涓ゆ潯璺湪涓嬩竴骞曠涓€鍦烘垬鏂楀墠浠ヨ缂濋噸鐜帮級
> 渚濇嵁锛歔V4 浠诲姟鏉縘(../plans/2026-12-28-v4-taskboard.md) 鍗蜂簩 B8锛沎B7 鏂囨湰鎶ュ憡](../research/2026-12-29-b7-text-lint.md)

## 1. 鐩告瘮鍒囩墖 6 鐨勫閲?
| 椤?| 鍒囩墖 6 | 鍒囩墖 7 |
|---|---|---|
| 鐜╂硶 / 鏁板€?/ 缁撴瀯 | 涓夊箷 2 鏅€?+ 1 棣栭闃舵銆佸矓璺簲閫変笁銆佷簨浠?鍟嗗簵/浼戞暣 | **+ 瑁傜紳鍥炲粖**锛氱浜屻€佷笁骞曡繘鍏ユ垬鏂楁埧 A 鍓嶅脊鍑猴紙涓婁竴骞曞矓璺湭閫夌殑涓ゆ潯璺級锛涗笉鏂板 `/trigger`锛涗笉鏀瑰師鏈夎矾绾垮鍔变笌闃舵鎺ㄨ繘 |
| 鐘舵€?| 闃舵 1鈥? | **+ 闃舵 7锛堣缂濊彍鍗曪級**锛歚ab_rift1` / `ab_rift2`锛堜袱鏉℃湭閫夎妭鐐?id锛夈€乣ab_rift_sel`锛堝綋鍓嶉€夋嫨锛夈€乣ab_rift_fight`锛堣缂濇垬鏂楄妭鐐?1..2锛夈€乣ab_rift_on`锛堣缂濆閬?鍟嗗簵杩斿洖鏍囪锛夈€乣ab_rift_gate`锛堟瘡骞曞彧寮逛竴娆★級 |
| 瑁傜紳鎴樻枟/绮捐嫳 | 鈥?| 鍦ㄦ湰骞曟甯搁樁娈垫晫娼杩藉姞璇ヨ妭鐐规湰骞曠殑涓€娉㈡晫浜猴紙`rift/wave/{nid}/{act}`锛岀敓鎴愬湪鎴樻枟鎴?A 鍧愭爣锛夛紱`run/cleared` 閲屽湪姝ｅ父娓呭満缁撶畻鍓嶈皟鐢?`rift/cleared`锛氬彂鑺傜偣閲戝竵/鍗拌锛岀簿鑻卞彟鍙戦殢鏈洪仐鐗╋紙闆嗛綈鍒?+10 閲戝厹搴曪級锛岄殢鍚庣户缁湰鍦烘垬鏂?|
| 瑁傜紳浼戞暣/濂囬亣/鍟嗗簵 | 鈥?| 浼戞暣锛氭不鐤楋紙`heal_amp` 瀵瑰簲鐨勭敓鍛斤級鍚庣洿鎺ュ紑鎵擄紱濂囬亣锛氬鐢ㄤ簨浠剁郴缁燂紙phase 4锛夛紝閫夊畬缁?`rift/event_done` 鍥炴垬鏂楋紱鍟嗗簵锛氬鐢ㄥ晢搴楋紙phase 5锛夛紝绂诲紑缁?`rift/shop_done` 鍥炴垬鏂?|
| 鏂囨湰 | 1,016 鏉?| 鏂板瑁傜紳鍥炲粖鏂囨锛堣彍鍗曘€佷簲鑺傜偣涓よ璇存槑銆侀€夋嫨/缁曞紑/寮€鎴?缁撶畻鎻愮ず锛夛紝鍏ㄩ儴杩囧鏉炬。 lint锛? 杩濊 |
| 绂荤嚎娴嬭瘯 | 鈥?| `test_build.py` 澧炲姞 B8 鏂█锛沗test_confirm_ingame.py` / `test_verb_ingame.py` / `test_stele_ingame.py` / `test_e2e_b4.py` / `test_e2e_b5.py` 鐨?phase 灞€鍐呭尯闂?`1..6` 鈫?`1..7`锛涚‖缂栫爜璁℃暟鏇存柊锛?95 鍑芥暟 / 1,021 鏂囦欢锛?|
| 鍒囩墖鍖?| 996 鏉＄洰 / 1,240,265 B | **1,034 鏉＄洰 / 1,259,909 B**锛坰ha256 `e7adf50623af575271bcfce47cfb803c3fb68879785d6c5f9e603a4573b66124`锛汻EADME 鏇存柊涓哄垏鐗?7锛?|
| CI | 鍒囩墖 6 | 鍒囩墖姝ラ鍒囧埌 **slice.7**锛涗粛鍏ㄧ绾?|

## 2. 璁捐

**涓€鍙ヨ瘽**锛氬矓璺綘娌¤蛋鐨勯偅涓ゆ潯璺病鏈夋秷澶扁€斺€斿畠浠垚浜嗐€岃缂濄€嶏紝鍦ㄤ笅涓€骞曠殑绗竴鍦烘垬鏂楀墠绛変綘锛涜繘鍘诲€熷畠鐨勬晫浜?棣堣禒锛屾垨缁曞紑銆?
### 2.1 鐘舵€佹満

1. **璁板綍**锛氬矓璺?`route/take{s}` 閫夊畾涓€鏉″悗锛屾妸鍙﹀涓や釜 offer 鐨勮妭鐐?id 渚濇鍐欏叆 `ab_rift1` / `ab_rift2`锛堥『搴忓浐瀹氾細鎸?offer 搴忓彿 1銆?銆? 涓湭琚€夌殑涓ら」锛夈€?2. **寮瑰嚭**锛歚room/arrive_fight` 鍦?`ab_room == combat_a` 涓?`ab_newact == 1` 涓?`ab_rift1 1..5` 鏃惰皟鐢?`rift/open`锛歚ab_rift_gate=1`銆乣ab_phase=7`锛屾樉绀鸿缂濊彍鍗曚笌鏍囬锛涢殢鍚庡悓涓€鍑芥暟閲岀殑 `execute if score #run ab_rift_gate matches 0 run function abyss:room/fight_begin` 鍥犱负 gate=1 鑰岃烦杩囷紝閬垮厤鑿滃崟杩樻病閫夊氨鐩存帴寮€鎵撱€?3. **閫夋嫨**锛歚run/pick1..3` 鍦?phase 7 鍒嗗彂鍒?`rift/pick1..3`锛堝師 2/3/4 闃舵鍒ゅ畾涓嶅彈褰卞搷锛夈€?/2 鎶?`ab_rift1/2` 鎷峰埌 `ab_rift_sel` 鍐?`rift/dispatch`锛堟寜鑺傜偣 id 璧?`start_fight` / `start_rest` / `start_event` / `start_shop`锛夛紱3 璧?`rift/dismiss`銆傜┖渚ф彁绀恒€岃缂濈殑杩欎竴渚ф槸绌虹殑銆傘€?4. **娓呯┖**锛氭墍鏈?`start_*` 涓?`dismiss` 閮芥竻 `ab_rift1/2`銆乣ab_rift_gate`銆乣ab_rift_on`銆俙dismiss` 鍥?`rift/resume_fight`锛堢洿鎺?`room/fight_begin`锛夛紱鎴樻枟绫昏 `ab_rift_fight` 骞惰皟鐢?`run/wave_start` + `rift/wave`锛涗紤鏁存不鐤楀畬鍥炴垬鏂楋紱濂囬亣/鍟嗗簵缃?`ab_rift_on=1` 杩涘叆 phase 4/5銆?5. **杩斿洖**锛歚event/choose{s}` 涓?`shop/leave` 鍦ㄥ師鏈夋敹灏惧墠妫€鏌?`ab_rift_on`锛屽垎鍒蛋 `rift/event_done`锛堟竻 `ab_event` 涓?`ab_rift_on` 鍚庡洖鎴樻枟锛夋垨 `rift/shop_done`锛堟竻 `ab_rift_on` 鍚庡洖鎴樻枟锛夛紱闈炶缂濊矾绾跨淮鎸佸師 `route/complete`銆?6. **缁撶畻**锛氭垬鏂楃被瑁傜紳鐨勬晫浜轰笌姝ｅ父闃舵鏁屾疆鍚屽満锛涘叏娓呭悗 `run/cleared` 鍏堣皟 `rift/cleared`锛堝彂閲戝竵/鍗拌/绮捐嫳閬楃墿骞舵竻 `ab_rift_fight`锛夛紝鍐嶈蛋鍘?`cleared_main` 鐨勯樁娈电粨绠椾笌鎺ㄨ繘銆?7. **闃舵 7 鐨勫眬鍐呰涔?*锛氳缂濊彍鍗曞睘浜庡眬鍐咃紙`ab_phase 7`锛夛紝闈欓粯鍒荤銆佸姩璇嶅眰銆佺‘璁ゅ崗璁€丠UD 鎻愮ず鍧囨妸 `1..7` 瑙嗕负灞€鍐咃紱`run/reset_scores` 鍦?`run/start` 鏃舵妸 `ab_rift1/2/sel/fight/on/gate` 鍏ㄦ竻 0銆?8. **姣忓箷涓€娆?*锛歚ab_rift_gate` 鍙槸 `arrive_fight` 鍐呯殑閲嶅叆闂搁棬锛坄rift/open` 缃?1锛宍start_*` / `dismiss` 娓?0锛夛紱姣忓箷鍙脊涓€娆＄敱銆岄€夋嫨鎴栫粫寮€閮戒細娓呯┖ `ab_rift1/2`锛屼笖鍙湁 `route/take` 鎵嶉噸鏂拌褰曘€嶄繚璇併€備笅涓€骞曠殑瑁傜紳鐢变笂涓€骞曞矓璺笁閫変竴閲嶆柊璁板綍銆?
### 2.2 涓轰粈涔堜笉澶嶇敤宀旇矾瀹屾垚娴佺▼

宀旇矾鑺傜偣鐨勫畬鎴愰€昏緫锛坄route/complete`锛変細鎶婇樁娈垫帹杩涘埌 3 骞舵墦寮€绉樺嵎涓夐€変竴锛涜€岃缂濆洖寤婂彂鐢熷湪銆屾湰骞曢樁娈?1 灏氭湭娓呭畬銆嶄箣鍓嶏紝鍙槸鎻掑叆涓€娈靛彲閫夊唴瀹癸紝缁撴潫鍚庡繀椤诲洖鍒版湰骞曠涓€鍦烘垬鏂楀苟缁х画姝ｅ父闃舵鎺ㄨ繘锛堟垬鏂椻啋绉樺嵎鈫掓垬鏂楁埧 B鈫掑矓璺€︼級銆傚洜姝よ缂濈殑濂囬亣/鍟嗗簵/鎴樻枟閮戒笉璋?`route/complete`锛岃€屾槸鍥炲埌 `room/fight_begin`锛涘鍔辩粨绠楀彧鍦?`rift/cleared` 鍐呭仛锛堜笌 `route/cleared` 鐩稿悓鐨勯噾甯?鍗拌瑙勫垯锛夛紝涓嶉鍏堟帹杩涢樁娈点€?
### 2.3 鏂囨

- 鑿滃崟锛氥€岃缂濆洖寤娿€嶃€屾湭閫夋嫨鐨勮矾鍦ㄨ缂濅腑鍥炲搷鈥斺€斿€熷叾闅惧害锛屾垨鎷惧叾棣堣禒锛涗篃鍙粫寮€锛岀户缁墠琛屻€傘€嶏紱閫夐」琛岀敱鑺傜偣 `label` / `name` / `desc` / 濂栧姳鏂囨鏋勬垚锛沗ab_pick1/2/3` 涓庢寜閽悓鍛戒护銆?- 寮€鎴橈細銆岃闅欎腑鐨勬晫娼€嶃€屾湭閫夋嫨鐨勮矾鍦ㄦ鍥炲搷鈥斺€旀竻绌烘晫浜猴紒銆嶃€岃闅欒們娓咃紒 閲戝竵 +N 鍗拌 +M銆嶏紱浼戞暣锛氥€屼綘鍦ㄨ缂濅腑鐨勪綑鐑惀鍦颁紤鏁达紝鍥炲 N 鐐圭敓鍛姐€傘€嶏紱缁曞紑锛氥€屼綘缁曞紑浜嗚缂濓紝缁х画鍓嶈銆傘€嶏紱濂囬亣/鍟嗗簵鏍囬鍓銆屽彟涓€鏉¤矾涓婄殑濂囬亣銆嶃€屾祦娴晢浜哄仠鍦ㄥ彟涓€鏉¤矾涓娿€嶃€?- 鏂版枃妗堝湪 `build.py` 鐨?`build_rift` 涓洿鎺ョ敓鎴愶紝鍏ㄩ儴杩?`lint_corpus` 鐨?pack 瀹芥澗妗ｏ紙0 杩濊锛夈€?
## 3. 楠屾敹鍒ゆ嵁涓庡疄娴?
| 鍒ゆ嵁 | 瀹炴祴 | 缁撹 |
|---|---|---|
| 绂荤嚎鏋勫缓 + 鍑芥暟/鏂囦欢璁℃暟 | `python tools/build.py`锛歚BUILD: 895 functions, 75 predicates, 1021 files`锛沗test_build.py` 289 PASS 琛?| **PASS** |
| 瑁傜紳鐘舵€佹祦涓庢帴绾匡紙绂荤嚎锛?| `test_build.py`锛歱hase 7 鍒嗘敮鍦?`run/pick` 鏈€鍚庛€乣room/arrive_fight` 鐨勮缂濋棬涓?`fight_begin`銆乣route/take` 璁板綍鏈€変袱璺€乣event/choose` / `shop/leave` 鐨?`ab_rift_on` 鍒嗘敮銆乣run/cleared` 涓?`rift/cleared` 鍏堜簬 `cleared_main`銆乣rift/*` 鍑芥暟涓庢尝娆″潗鏍?| **PASS** |
| 鍏ㄩ噺璇枡 lint | `python tools/lint_corpus.py`锛歚texts=1016 (stele=87 narrative=740 ui=189) violations=0 unclassified=0 problems=0 pack_components=1336` | **PASS** |
| 绂荤嚎鍥炲綊 | `test_build` PASS銆乣test_confirm_ingame` 183銆乣test_flip_ingame` 101銆乣test_verb_ingame` 118銆乣test_stele_ingame` 458銆乣test_echo_ingame` 149銆乣test_verb_texts` 2104/2104銆乣test_stele` 284銆乣test_stele_pool` 9/9銆乣test_stele_echo` 8/8銆乣test_lint_corpus` 178銆乣test_resources` 40銆乣test_slice` PASS銆乣test_e2e_v4` PASS銆乣test_e2e_b4` PASS銆乣test_e2e_b5` PASS銆乣gen_world --check` 10/10 rooms OK | **PASS** |
| 鍒囩墖鍖呯‘瀹氭€т笌缁撴瀯 | `make_slice.py` 鈫?`dist/bounty-abyss-v4.0.0-slice.7.zip`锛?,034 鏉＄洰锛?,259,890 B锛宻ha256 `e7adf50623af575271bcfce47cfb803c3fb68879785d6c5f9e603a4573b66124`锛夛紱`test_slice.py` 54 PASS锛涘垏鐗?1鈥? 鐨?zip 鏈敼鍔?| **PASS** |
| 瀹炴満锛氳缂濆洖寤?| 鏈窇锛堟湭鍚姩鎺㈤拡鏈嶏紱闇€瑕?Fabric 1.20.1 + mineflayer + RCON锛夛紱B8 浜や簰锛堣彍鍗曠偣鍑汇€侀€夋嫨鎴樻枟鍚庢晫娼拷鍔犮€佸叏娓呭悗棰濆濂栧姳銆佸閬?鍟嗗簵杩斿洖鎴樻枟锛夋湭楠岃瘉 | **鏈獙璇?* |
| 瀹炴満锛欱2鈥揃5 / 鏂囨湰鎺㈤拡鍥炲綊 | 鏈垏鐗囨湭閲嶈窇锛涘紩鐢ㄥ垏鐗?6 鍙戝竷璁板綍锛?1/106/89/105/22锛?| **鏈獙璇侊紙鏈垏鐗囷級** |
| 鐪熶汉瑙傛劅 / 鐪熶汉娴佺▼ | 鏈仛 | **鏈獙璇?* |

## 4. 鏀瑰姩闈?
- 鏀癸細`tools/build.py`锛堟柊澧?`build_rift` 鍙?38 涓?`rift/*` + `room/fight_begin` 鍑芥暟锛沗ab_phase` 鍔?7锛沗run/pick`銆乣load/run tick` 鎸囧崡銆乣room/arrive_fight`銆乣route/take`銆乣event/choose`銆乣shop/leave`銆乣run/cleared`銆佺姸鎬佺洰鏍囦笌閲嶇疆锛夛紱`tools/confirm_ingame.py`銆乣tools/verb_ingame.py`銆乣tools/stele_ingame.py`锛坧hase 1..6 鈫?1..7锛夛紱`tests/test_build.py`锛圔8 鏂█ + 鎴块棿鎺ョ嚎璋冩暣锛夈€乣tests/test_confirm_ingame.py`銆乣tests/test_verb_ingame.py`銆乣tests/test_stele_ingame.py`銆乣tests/test_e2e_b4.py`銆乣tests/test_e2e_b5.py`锛?..7锛夈€乣tests/test_flip_ingame.py`锛堟枃浠舵暟 983鈫?021锛夈€乣tests/test_lint_corpus.py`锛堝嚱鏁版暟 857鈫?95锛夈€乣tests/test_verb_ingame.py`锛堣鏁版枃瀛楋級锛沗tools/make_slice.py`锛堝垏鐗?7 README/甯搁噺锛夈€乣tests/test_slice.py`锛堝垏鐗?7 甯搁噺 + B8 鍏抽敭璇嶏級銆乣.github/workflows/ci.yml`锛坰lice.7 涓庨獙璇佺姸鎬佹枃妗ｆ寚閽堬級锛沗docs/plans/2026-12-28-v4-taskboard.md`銆乣docs/versions/README.md`銆佹牴 `README.md`銆侀」鐩?`README.md`銆乣daily/2026-12-29.md`锛沗pack/` 閲嶇敓鎴愶紱`dist/bounty-abyss-v4.0.0-slice.7.zip`銆?- 鏂版枃浠讹細`docs/versions/v4-slice.7.md`锛堟湰鏂囷級銆?
## 5. 澶嶇幇

```powershell
Set-Location D:\Workspace\Mcproj\projects\bounty-abyss
$env:PYTHONIOENCODING='utf-8'
python tools\build.py                   # BUILD: 895 functions, 75 predicates, 1021 files
python tools\lint_corpus.py             # 1016 texts, 0 violations
python tests\test_build.py              # PASS
python tests\test_confirm_ingame.py     # 183 PASS
python tests\test_flip_ingame.py        # 101 PASS
python tests\test_verb_ingame.py        # 118 PASS
python tests\test_verb_texts.py         # 2104/2104
python tests\test_stele_ingame.py       # PASS
python tests\test_echo_ingame.py        # 149 PASS
python tests\test_lint_corpus.py        # 178 PASS
python tools\gen_world.py --check       # 10/10 rooms OK
python tools\make_slice.py              # -> dist\bounty-abyss-v4.0.0-slice.7.zip
python tests\test_slice.py              # PASS
python tests\test_e2e_v4.py             # PASS
python tests\test_e2e_b4.py             # PASS
python tests\test_e2e_b5.py             # PASS
```

## 6. 鏈獙璇?/ 闄愬埗

- **鏈仛瀹炴満 E2E**锛欱8 鐨勮缂濊彍鍗曠偣鍑汇€佽拷鍔犳晫娼笌姝ｅ父鏁屾疆鍚屽満娓呯┖鍒ゅ畾銆乣rift/cleared` 鐨勯澶栭噾甯?鍗拌/閬楃墿缁撶畻銆佷簨浠?鍟嗗簵瑁傜紳閫夊畬鍥炴垬鏂楃殑瀹屾暣閾捐矾锛屽彧鍦ㄧ绾跨敓鎴愭柇瑷€涓庣姸鎬佹満浠ｇ爜灞傞獙璇侊紱鏈惎鍔ㄦ帰閽堟湇銆?- **杈圭晫**锛氬彧鍦ㄧ浜屻€佷笁骞曡繘鍏ユ垬鏂楁埧 A 鏃惰Е鍙戯紙绗竴骞曟病鏈変笂涓€骞曞矓璺彲璁帮級锛涙瘡骞曞彧寮逛竴娆★紱缁曞紑浼氭竻绌轰袱鏉¤缂濊褰曪紱鎴樻枟/绮捐嫳瑁傜紳鏁屼汉涓庢甯搁樁娈垫晫娼悓鍦猴紝闇€涓€骞舵竻绌猴紱涓嶅仛瑁傜紳涓撳睘鎴块棿涓庣編鏈紱瑁傜紳濂栧姳鑰﹀悎 `route/cleared` 鐨勯儴鍒嗚鍒欙紙閲戝竵/鍗拌銆佺簿鑻遍仐鐗╋級锛屾湭濂楃敤 `route/cleared` 鐨勫叾浣欏垎鏀紙濡傛煇浜涢仐鐗?鍗忓悓鍙綔鐢ㄤ簬姝ｅ父娓呭満缁撶畻鈥斺€旇 `rift/cleared` 鐨勫疄鐜帮細浠?`wave_gold` / `wave_heal` 涓庡崱 7 鐢熸晥锛夈€?- **鏂囨湰**锛氳缂濇枃妗堣蛋 pack 瀹芥澗妗?lint锛? 鏉￠鏍肩‖瑙勫垯锛夛紝鏈寜纰戞枃/鍙欎簨妗ｉ€愭潯浜哄伐瀹¤銆?- **鍒囩墖 6 鐨勫疄鏈哄洖褰?*锛圔2鈥揃5銆佹枃鏈帰閽堬級鏈垏鐗囨湭閲嶈窇锛屼粛浠?`v4-slice.6.md` 鐨勮褰曚负鍑嗐€?
## 7. 鍙戝竷鐗?
- `dist/bounty-abyss-v4.0.0-slice.7.zip`锛?,034 鏉＄洰锛?,259,890 B锛宻ha256 `e7adf50623af575271bcfce47cfb803c3fb68879785d6c5f9e603a4573b66124`锛?- `docs/versions/v4-slice.7.md`锛堟湰鏂囷級
- 鍒囩墖 1鈥? 鐨?zip 淇濈暀鍦?`dist/`锛屼笉鍐嶅崟鐙彂 tag锛涘垏鐗?6 鏂囨。瑙?[v4-slice.6.md](v4-slice.6.md)銆?