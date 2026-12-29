# C3-3 选职石台·游侠：未解锁（缺 tag=ab_unlock_3）拒绝并提示；已解锁写 @s ab_class=2
advancement revoke @s only abyss:class_select_ranger
execute unless entity @s[tag=ab_unlock_3] run tellraw @s [{"text":"[职业] ","color":"gold","bold":true},{"text":"需觉醒·第二枚箭袋（30 印记）才能选择游侠。","color":"yellow"}]
execute unless entity @s[tag=ab_unlock_3] run playsound minecraft:entity.villager.no master @s ~ ~ ~ 0.7 1.0
execute if entity @s[tag=ab_unlock_3] run scoreboard players set @s ab_class 2
execute if entity @s[tag=ab_unlock_3] run tellraw @s [{"text":"[职业] ","color":"gold","bold":true},{"text":"已选择游侠，开局时生效。","color":"green"}]
execute if entity @s[tag=ab_unlock_3] run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.2
