# 右键碑身 interaction 的进度奖励：按命中的槽位读碑，随后撤销进度以便再次触发
execute as @s[advancements={abyss:stele_read={stele_1=true}}] run function abyss:stele/read/1
execute as @s[advancements={abyss:stele_read={stele_2=true}}] run function abyss:stele/read/2
execute as @s[advancements={abyss:stele_read={stele_3=true}}] run function abyss:stele/read/3
execute as @s[advancements={abyss:stele_read={stele_4=true}}] run function abyss:stele/read/4
execute as @s[advancements={abyss:stele_read={stele_5=true}}] run function abyss:stele/read/5
execute as @s[advancements={abyss:stele_read={stele_6=true}}] run function abyss:stele/read/6
execute as @s[advancements={abyss:stele_read={stele_7=true}}] run function abyss:stele/read/7
execute as @s[advancements={abyss:stele_read={stele_8=true}}] run function abyss:stele/read/8
execute as @s[advancements={abyss:stele_read={stele_9=true}}] run function abyss:stele/read/9
execute as @s[advancements={abyss:stele_read={stele_10=true}}] run function abyss:stele/read/10
execute as @s[advancements={abyss:stele_read={stele_11=true}}] run function abyss:stele/read/11
execute as @s[advancements={abyss:stele_read={stele_12=true}}] run function abyss:stele/read/12
advancement revoke @s only abyss:stele_read
