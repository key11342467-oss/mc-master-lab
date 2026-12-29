# C4 W3 日期回退与懒重置：@s ab_daily_day 与 #daily ab_day 不同 → ab_daily_today=0、ab_daily_day=今天
execute unless score #daily ab_day matches 20000101.. run scoreboard players set #daily ab_day 20261229
execute unless score @s ab_daily_day = #daily ab_day run scoreboard players set @s ab_daily_today 0
execute unless score @s ab_daily_day = #daily ab_day run scoreboard players operation @s ab_daily_day = #daily ab_day
