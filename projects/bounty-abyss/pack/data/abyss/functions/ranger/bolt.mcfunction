# C3-3 弩射击计次命中：去抖锁 2 tick；战斗阶段且 ab_cd3 就绪时释放穿云箭
scoreboard players set #run ab_shot_lock 2
execute if score #run ab_phase matches 1 if score #run ab_cd3 matches 0 run function abyss:skill/use/4
