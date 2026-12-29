execute if score #run ab_lv10 matches 1.. run function abyss:finish/contract_penalty
execute if score #run ab_lv44 matches 1.. run function abyss:finish/hoard
execute if score #run ab_run_marks matches ..0 run scoreboard players set #run ab_run_marks 0
scoreboard players operation #m ab_tmp = #run ab_run_marks
scoreboard players operation #g ab_tmp = #run ab_gold_total
scoreboard players operation #k ab_tmp = #run ab_kills
function abyss:daily/record
execute if score #run ab_run_marks matches 1.. run scoreboard players operation @s ab_marks += #run ab_run_marks
scoreboard players set #run ab_run_marks 0
