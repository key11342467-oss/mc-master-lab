# B3 刻碑记录（stele/carve 末尾调用）：上一碑 pid + 到过岔路记一道痕（上限 6）
scoreboard players operation #echo_pid ab_echo = #st_sel ab_stele
execute if score #run ab_hit_fork matches 1 run scoreboard players add #echo_crack ab_echo 1
execute if score #echo_crack ab_echo matches 7.. run scoreboard players set #echo_crack ab_echo 6
