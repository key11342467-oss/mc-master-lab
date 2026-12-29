execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2..4 unless score #run ab_phase matches 7 run tellraw @s [{"text":"现在没有可以选择的选项。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer3 ab_tmp matches 0 run tellraw @s [{"text":"这个选项是空的，请选择其他秘卷。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer3 ab_tmp matches 1.. run function abyss:run/take_offer3
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 4 run function abyss:event/pick3
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 3 run function abyss:route/pick3
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 7 run function abyss:rift/pick3
