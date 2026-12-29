# C3-3 选职石台·剑士：写 @s ab_class=1（持久，非 trigger；开局复制到 #run ab_class）
advancement revoke @s only abyss:class_select_blade
scoreboard players set @s ab_class 1
tellraw @s [{"text":"[职业] ","color":"gold","bold":true},{"text":"已选择剑士，开局时生效。","color":"green"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.2
