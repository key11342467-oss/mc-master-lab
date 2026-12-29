# B9 存在型精英：第 3 幕可安抚提示
tellraw @s [{"text":"此刻可以安抚。","color":"yellow"},{"text":"  "},{"text":"[ 安抚 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_soothe set 1"},"hoverEvent":{"action":"show_text","contents":"安抚它，获得遗物"}},{"text":"  "},{"text":"[ 摆脱 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_soothe set 2"},"hoverEvent":{"action":"show_text","contents":"让它散去，不获得遗物"}}]
playsound minecraft:block.note_block.bell master @s ~ ~ ~ 0.7 1.5
