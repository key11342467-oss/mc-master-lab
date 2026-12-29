execute if score @s ab_start matches 1.. run function abyss:lobby/start_request
execute if score @s ab_help matches 1.. run function abyss:lobby/help
execute if score @s ab_abandon matches 1.. run function abyss:lobby/abandon_request
execute if score @s ab_pick1 matches 4 run function abyss:run/take_offer4_request
execute if score @s ab_pick1 matches 1..3 run function abyss:run/pick1
execute if score @s ab_pick2 matches 1.. run function abyss:run/pick2
execute if score @s ab_pick3 matches 1.. run function abyss:run/pick3
execute if score @s ab_buy matches 1.. run function abyss:run/buy_heal
execute if score @s ab_reroll matches 1.. run function abyss:run/reroll_request
execute if score @s ab_deck matches 1.. run function abyss:run/deck
execute if score @s ab_shop1 matches 1.. run function abyss:shop/buy1
execute if score @s ab_shop2 matches 1.. run function abyss:shop/buy2
execute if score @s ab_shop3 matches 1.. run function abyss:shop/buy3
execute if score @s ab_leave matches 1.. run function abyss:run/leave
execute if score @s ab_read matches 1.. run function abyss:stele/read_request
execute if score @s ab_verb matches 1.. run function abyss:verb/request
execute if score @s ab_word matches 1..9 run function abyss:confirm/save
execute if score @s ab_word matches 10.. run function abyss:confirm/bad
execute if score @s ab_soothe matches 1.. run function abyss:presence/soothe
execute if score @s ab_altar matches 1.. run function abyss:word_altar/offer
execute if score @s ab_codex matches 1 run function abyss:codex/page/1
execute if score @s ab_codex matches 2 run function abyss:codex/page/2
execute if score @s ab_codex matches 3 run function abyss:codex/page/3
execute if score @s ab_codex matches 4 run function abyss:codex/page/4
execute if score @s ab_codex matches 5 run function abyss:codex/page/5
execute if score @s ab_codex matches 6 run function abyss:codex/page/6
execute if score @s ab_codex matches 7 run function abyss:codex/page/7
execute if score @s ab_codex matches 8 run function abyss:codex/page/8
execute if score @s ab_codex matches 9 run function abyss:codex/page/9
execute if score @s ab_unlock matches 1..8 run function abyss:unlock/buy
execute if score @s ab_unlock matches 9 run function abyss:unlock/show
execute if score @s ab_daily matches 1 run function abyss:daily/show
execute if score @s ab_daily matches 2 run function abyss:daily/start
execute if score @s ab_contract_pick matches 0..13 run function abyss:contract/pick
execute if score @s ab_skill matches 1 if score #run ab_class matches 2 if score #run ab_phase matches 1 run function abyss:skill/use/5
scoreboard players set @s ab_start 0
scoreboard players set @s ab_help 0
scoreboard players set @s ab_abandon 0
scoreboard players set @s ab_pick1 0
scoreboard players set @s ab_pick2 0
scoreboard players set @s ab_pick3 0
scoreboard players set @s ab_buy 0
scoreboard players set @s ab_reroll 0
scoreboard players set @s ab_deck 0
scoreboard players set @s ab_shop1 0
scoreboard players set @s ab_shop2 0
scoreboard players set @s ab_shop3 0
scoreboard players set @s ab_leave 0
scoreboard players set @s ab_read 0
scoreboard players set @s ab_verb 0
scoreboard players set @s ab_word 0
scoreboard players set @s ab_soothe 0
scoreboard players set @s ab_altar 0
scoreboard players set @s ab_codex 0
scoreboard players set @s ab_unlock 0
scoreboard players set @s ab_daily 0
scoreboard players set @s ab_contract_pick -1
scoreboard players set @s ab_skill 0
scoreboard players enable @s ab_start
scoreboard players enable @s ab_help
scoreboard players enable @s ab_abandon
scoreboard players enable @s ab_pick1
scoreboard players enable @s ab_pick2
scoreboard players enable @s ab_pick3
scoreboard players enable @s ab_buy
scoreboard players enable @s ab_reroll
scoreboard players enable @s ab_deck
scoreboard players enable @s ab_shop1
scoreboard players enable @s ab_shop2
scoreboard players enable @s ab_shop3
scoreboard players enable @s ab_leave
scoreboard players enable @s ab_read
scoreboard players enable @s ab_verb
scoreboard players enable @s ab_word
scoreboard players enable @s ab_soothe
scoreboard players enable @s ab_altar
scoreboard players enable @s ab_codex
scoreboard players enable @s ab_unlock
scoreboard players enable @s ab_daily
scoreboard players enable @s ab_contract_pick
scoreboard players enable @s ab_skill
