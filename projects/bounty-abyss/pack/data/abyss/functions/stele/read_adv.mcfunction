# 右键碑身 interaction 的进度奖励：12 个单 criterion 进度各自完成后按槽位读碑，再撤销该进度以便再次触发
execute as @s[advancements={abyss:stele_read_1={c=true}}] run function abyss:stele/read/1
execute as @s[advancements={abyss:stele_read_2={c=true}}] run function abyss:stele/read/2
execute as @s[advancements={abyss:stele_read_3={c=true}}] run function abyss:stele/read/3
execute as @s[advancements={abyss:stele_read_4={c=true}}] run function abyss:stele/read/4
execute as @s[advancements={abyss:stele_read_5={c=true}}] run function abyss:stele/read/5
execute as @s[advancements={abyss:stele_read_6={c=true}}] run function abyss:stele/read/6
execute as @s[advancements={abyss:stele_read_7={c=true}}] run function abyss:stele/read/7
execute as @s[advancements={abyss:stele_read_8={c=true}}] run function abyss:stele/read/8
execute as @s[advancements={abyss:stele_read_9={c=true}}] run function abyss:stele/read/9
execute as @s[advancements={abyss:stele_read_10={c=true}}] run function abyss:stele/read/10
execute as @s[advancements={abyss:stele_read_11={c=true}}] run function abyss:stele/read/11
execute as @s[advancements={abyss:stele_read_12={c=true}}] run function abyss:stele/read/12
advancement revoke @s only abyss:stele_read_1
advancement revoke @s only abyss:stele_read_2
advancement revoke @s only abyss:stele_read_3
advancement revoke @s only abyss:stele_read_4
advancement revoke @s only abyss:stele_read_5
advancement revoke @s only abyss:stele_read_6
advancement revoke @s only abyss:stele_read_7
advancement revoke @s only abyss:stele_read_8
advancement revoke @s only abyss:stele_read_9
advancement revoke @s only abyss:stele_read_10
advancement revoke @s only abyss:stele_read_11
advancement revoke @s only abyss:stele_read_12
