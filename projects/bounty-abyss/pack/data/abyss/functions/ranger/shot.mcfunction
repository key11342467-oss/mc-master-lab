# C3-3 弓射击计次命中：去抖锁 2 tick；战斗阶段且 ab_cd2 就绪时释放追猎箭
scoreboard players set #run ab_shot_lock 2
execute if score #run ab_phase matches 1 if score #run ab_cd2 matches 0 run function abyss:skill/use/3
