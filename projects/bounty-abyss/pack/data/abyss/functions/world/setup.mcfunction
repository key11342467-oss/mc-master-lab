# Place the 10 first-act rooms (operator command; safe to re-run).
# Marker entities are the gate triggers walked into in phase 6 (see gen_world.GATES).
execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_gate]
execute in minecraft:overworld run place template abyss:rooms/camp 1856 251 2080
execute in minecraft:overworld run place template abyss:rooms/entrance 1904 251 2080
execute in minecraft:overworld run place template abyss:rooms/combat_a 1952 251 2080
execute in minecraft:overworld run place template abyss:rooms/combat_b 2000 251 2080
execute in minecraft:overworld run place template abyss:rooms/fork 2048 251 2080
execute in minecraft:overworld run place template abyss:rooms/elite 2048 251 2032
execute in minecraft:overworld run place template abyss:rooms/rest 2048 251 1984
execute in minecraft:overworld run place template abyss:rooms/event 2048 251 1936
execute in minecraft:overworld run place template abyss:rooms/shop 2048 251 1888
execute in minecraft:overworld run place template abyss:rooms/boss 2096 251 1888
execute in minecraft:overworld run summon minecraft:marker 1869.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1917.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1917.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1965.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1965.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2013.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2013.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2073.5 252.0 2093.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2049.5 252.0 2093.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2033.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2057.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1985.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2009.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1937.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1961.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1889.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1913.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2109.5 252.0 1913.5 {Tags:["ab_gate"]}
# B2 碑林：12 座碑（抛光深板岩 + 錾制深板岩 + 灯笼）、interaction 命中箱、碑文重绘
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_1]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_2]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_3]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_4]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_5]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_6]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_7]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_8]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_9]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_10]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_11]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_12]
execute in minecraft:overworld run setblock 1865 252 2084 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1865 253 2084 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1865 254 2084 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1865.5 252.0 2084.5 {Tags:["ab_stele_int_1"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1867 252 2084 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1867 253 2084 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1867 254 2084 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1867.5 252.0 2084.5 {Tags:["ab_stele_int_2"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1871 252 2084 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1871 253 2084 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1871 254 2084 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1871.5 252.0 2084.5 {Tags:["ab_stele_int_3"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1873 252 2084 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1873 253 2084 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1873 254 2084 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1873.5 252.0 2084.5 {Tags:["ab_stele_int_4"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1861 252 2089 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1861 253 2089 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1861 254 2089 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1861.5 252.0 2089.5 {Tags:["ab_stele_int_5"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1861 252 2092 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1861 253 2092 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1861 254 2092 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1861.5 252.0 2092.5 {Tags:["ab_stele_int_6"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1861 252 2095 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1861 253 2095 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1861 254 2095 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1861.5 252.0 2095.5 {Tags:["ab_stele_int_7"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1861 252 2098 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1861 253 2098 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1861 254 2098 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1861.5 252.0 2098.5 {Tags:["ab_stele_int_8"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1878 252 2089 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1878 253 2089 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1878 254 2089 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1878.5 252.0 2089.5 {Tags:["ab_stele_int_9"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1878 252 2092 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1878 253 2092 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1878 254 2092 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1878.5 252.0 2092.5 {Tags:["ab_stele_int_10"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1878 252 2095 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1878 253 2095 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1878 254 2095 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1878.5 252.0 2095.5 {Tags:["ab_stele_int_11"],width:1.6f,height:2.8f,response:1b}
execute in minecraft:overworld run setblock 1878 252 2098 minecraft:polished_deepslate
execute in minecraft:overworld run setblock 1878 253 2098 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1878 254 2098 minecraft:lantern[hanging=false]
execute in minecraft:overworld run summon minecraft:interaction 1878.5 252.0 2098.5 {Tags:["ab_stele_int_12"],width:1.6f,height:2.8f,response:1b}
function abyss:stele/paint_all
