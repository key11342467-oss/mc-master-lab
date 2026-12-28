# 刻碑后的提示（在 run/cleanup 之后调用：玩家已回营地、回合已清场）
tellraw @s [{"text":"◆ ","color":"gold"},{"text":"碑林记下了这一局。","color":"gray"},{"text":" "},{"text":"[ 读最近的碑 ]","color":"gold","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_read set 13"},"hoverEvent":{"action":"show_text","contents":"读一读刚刚刻下的那块碑"}}]
playsound minecraft:block.grindstone.use master @s ~ ~ ~ 0.55 0.9
