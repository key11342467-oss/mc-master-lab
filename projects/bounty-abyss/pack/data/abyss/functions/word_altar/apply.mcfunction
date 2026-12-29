# B10 开局复原：world/setup 重放房间后，按已长出标记把桥 / 水 / 路重新放回
execute if score #raised_bridge ab_waltar matches 1 run function abyss:word_altar/place/bridge
execute if score #raised_water ab_waltar matches 1 run function abyss:word_altar/place/water
execute if score #raised_road ab_waltar matches 1 run function abyss:word_altar/place/road
