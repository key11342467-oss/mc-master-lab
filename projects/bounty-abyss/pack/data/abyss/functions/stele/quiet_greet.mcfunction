# 重进后（静默刻碑之后）：清场回营、重绘碑林、告知上一局已刻碑
scoreboard players set #run ab_quiet 0
function abyss:run/cleanup
function abyss:stele/paint_all
tellraw @s [{"text":"◆ ","color":"gold"},{"text":"上一局没有走到尽头，碑替你记下了。","color":"gray"},{"text":" "},{"text":"[ 读最近的碑 ]","color":"gold","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_read set 13"},"hoverEvent":{"action":"show_text","contents":"读一读刚刚刻下的那块碑"}}]
playsound minecraft:block.grindstone.use master @s ~ ~ ~ 0.55 0.9
