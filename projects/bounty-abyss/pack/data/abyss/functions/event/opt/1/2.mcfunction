scoreboard players set #run ab_choose_ev 1
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/1/2
tellraw @s [{"text":"金币沉入泉底，泉水吐出一枚刻着悬赏纹章的印记。","color":"green"}]
