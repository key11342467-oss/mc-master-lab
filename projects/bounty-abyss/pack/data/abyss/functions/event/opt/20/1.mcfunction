scoreboard players set #run ab_choose_ev 20
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/20/1
tellraw @s [{"text":"水舀到一半，舟底露出一只油布包。包里有几枚铜钱和一张旧契。","color":"green"}]
