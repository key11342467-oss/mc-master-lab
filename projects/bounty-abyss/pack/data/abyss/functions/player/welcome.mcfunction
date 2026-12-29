# first-join welcome with clickable buttons
tellraw @s [{"text":"◆ 欢迎来到悬赏深渊 ◆","color":"gold","bold":true}]
tellraw @s [{"text":"肉鸽试炼：3 幕 × 3 阶段，44 张秘卷、4 大流派、20 件遗物与 20 场奇遇，挑战 3 个首领。","color":"gray"}]
tellraw @s [{"text":"[ 开始挑战 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_start set 1"},"hoverEvent":{"action":"show_text","contents":"开始一局悬赏深渊"}},{"text":"   "},{"text":"[ 查看玩法 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_help set 1"},"hoverEvent":{"action":"show_text","contents":"查看规则与操作"}}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.0
