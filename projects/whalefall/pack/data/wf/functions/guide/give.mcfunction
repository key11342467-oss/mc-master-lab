scoreboard players set @s wf_help 0
scoreboard players enable @s wf_help
function wf:give_book
tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"点击 ","color":"white"},{"text":"[落潮]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger wf_tide"}},{"text":" 换一条命（把家当留在回潮匣，只带左手物品）；输入 /trigger wf_help 可再看规则。","color":"white"}]
