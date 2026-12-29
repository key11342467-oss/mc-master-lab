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
# C3-3 营地选职石台：右键选剑士/游侠（进度 class_select_blade / class_select_ranger）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_class_blade_int]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_class_ranger_int]
execute in minecraft:overworld run summon minecraft:interaction 1860.5 252 2097.5 {Tags:["ab_class_blade_int"],width:1.0f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1863.5 252 2094.5 {Tags:["ab_class_ranger_int"],width:1.0f,height:2.0f,response:1b}
# B4 动词层：9 间房 × 5 触（4 触石 + 1 滑石地面）、45 个单字浮字、36 个命中箱
# 命中箱只带一个精确 tag（advancement nbt 严格匹配），旧箱按 36 个精确 tag 逐个清除（每箱一个单 criterion 进度）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_1]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_1]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_1]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_1]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_2]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_2]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_2]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_2]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_3]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_3]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_3]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_3]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_4]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_4]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_4]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_4]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_5]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_5]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_5]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_5]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_6]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_6]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_6]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_6]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_7]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_7]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_7]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_7]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_8]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_8]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_8]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_8]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_m_9]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_l_9]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_s_9]
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_r_9]
execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_verb_label]
execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_verb_txt]
execute in minecraft:overworld run setblock 1907 252 2083 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1927 252 2083 minecraft:amethyst_block
execute in minecraft:overworld run setblock 1907 252 2103 minecraft:lodestone
execute in minecraft:overworld run setblock 1927 252 2103 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 1916 251 2100 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1916 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1917 251 2100 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1917 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1955 252 2083 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 1975 252 2083 minecraft:amethyst_block
execute in minecraft:overworld run setblock 1955 252 2103 minecraft:lodestone
execute in minecraft:overworld run setblock 1975 252 2103 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 1964 251 2100 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1964 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1965 251 2100 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 1965 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2003 252 2083 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2023 252 2083 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2003 252 2103 minecraft:lodestone
execute in minecraft:overworld run setblock 2023 252 2103 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2012 251 2100 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2012 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2013 251 2100 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2013 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2051 252 2083 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2071 252 2083 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2051 252 2103 minecraft:lodestone
execute in minecraft:overworld run setblock 2071 252 2103 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2060 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2060 251 2102 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 2101 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 2102 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2052 252 2036 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2070 252 2036 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2052 252 2054 minecraft:lodestone
execute in minecraft:overworld run setblock 2070 252 2054 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2060 251 2053 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2060 251 2054 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 2053 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 2054 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2051 252 1987 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2071 252 1987 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2051 252 2007 minecraft:lodestone
execute in minecraft:overworld run setblock 2071 252 2007 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2060 251 1996 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2060 251 1997 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 1996 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 1997 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2051 252 1939 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2071 252 1939 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2051 252 1959 minecraft:lodestone
execute in minecraft:overworld run setblock 2071 252 1959 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2060 251 1956 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2060 251 1957 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 1956 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 1957 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2051 252 1891 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2071 252 1891 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2051 252 1911 minecraft:lodestone
execute in minecraft:overworld run setblock 2071 252 1911 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2060 251 1900 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2060 251 1901 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 1900 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2061 251 1901 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2099 252 1891 minecraft:chiseled_deepslate
execute in minecraft:overworld run setblock 2119 252 1891 minecraft:amethyst_block
execute in minecraft:overworld run setblock 2099 252 1911 minecraft:lodestone
execute in minecraft:overworld run setblock 2119 252 1911 minecraft:chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2108 251 1904 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2108 251 1905 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2109 251 1904 minecraft:mossy_stone_bricks
execute in minecraft:overworld run setblock 2109 251 1905 minecraft:mossy_stone_bricks
execute in minecraft:overworld run summon minecraft:interaction 1907.5 252.0 2083.5 {Tags:["ab_verb_m_1"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1927.5 252.0 2083.5 {Tags:["ab_verb_l_1"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1907.5 252.0 2103.5 {Tags:["ab_verb_s_1"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1927.5 252.0 2103.5 {Tags:["ab_verb_r_1"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1955.5 252.0 2083.5 {Tags:["ab_verb_m_2"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1975.5 252.0 2083.5 {Tags:["ab_verb_l_2"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1955.5 252.0 2103.5 {Tags:["ab_verb_s_2"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 1975.5 252.0 2103.5 {Tags:["ab_verb_r_2"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2003.5 252.0 2083.5 {Tags:["ab_verb_m_3"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2023.5 252.0 2083.5 {Tags:["ab_verb_l_3"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2003.5 252.0 2103.5 {Tags:["ab_verb_s_3"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2023.5 252.0 2103.5 {Tags:["ab_verb_r_3"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 2083.5 {Tags:["ab_verb_m_4"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 2083.5 {Tags:["ab_verb_l_4"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 2103.5 {Tags:["ab_verb_s_4"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 2103.5 {Tags:["ab_verb_r_4"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2052.5 252.0 2036.5 {Tags:["ab_verb_m_5"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2070.5 252.0 2036.5 {Tags:["ab_verb_l_5"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2052.5 252.0 2054.5 {Tags:["ab_verb_s_5"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2070.5 252.0 2054.5 {Tags:["ab_verb_r_5"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 1987.5 {Tags:["ab_verb_m_6"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 1987.5 {Tags:["ab_verb_l_6"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 2007.5 {Tags:["ab_verb_s_6"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 2007.5 {Tags:["ab_verb_r_6"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 1939.5 {Tags:["ab_verb_m_7"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 1939.5 {Tags:["ab_verb_l_7"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 1959.5 {Tags:["ab_verb_s_7"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 1959.5 {Tags:["ab_verb_r_7"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 1891.5 {Tags:["ab_verb_m_8"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 1891.5 {Tags:["ab_verb_l_8"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2051.5 252.0 1911.5 {Tags:["ab_verb_s_8"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2071.5 252.0 1911.5 {Tags:["ab_verb_r_8"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2099.5 252.0 1891.5 {Tags:["ab_verb_m_9"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2119.5 252.0 1891.5 {Tags:["ab_verb_l_9"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2099.5 252.0 1911.5 {Tags:["ab_verb_s_9"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:interaction 2119.5 252.0 1911.5 {Tags:["ab_verb_r_9"],width:1.1f,height:2.0f,response:1b}
execute in minecraft:overworld run summon minecraft:text_display 1907.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_m_1"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1927.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_l_1"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1907.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_s_1"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1927.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_r_1"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1917.0 254.55 2101.0 {Tags:["ab_verb_label","ab_verb_w_1"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1955.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_m_2"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1975.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_l_2"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1955.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_s_2"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1975.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_r_2"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 1965.0 254.55 2101.0 {Tags:["ab_verb_label","ab_verb_w_2"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2003.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_m_3"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2023.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_l_3"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2003.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_s_3"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2023.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_r_3"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2013.0 254.55 2101.0 {Tags:["ab_verb_label","ab_verb_w_3"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_m_4"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 2083.5 {Tags:["ab_verb_label","ab_verb_l_4"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_s_4"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 2103.5 {Tags:["ab_verb_label","ab_verb_r_4"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2061.0 254.55 2102.0 {Tags:["ab_verb_label","ab_verb_w_4"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2052.5 254.55 2036.5 {Tags:["ab_verb_label","ab_verb_m_5"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2070.5 254.55 2036.5 {Tags:["ab_verb_label","ab_verb_l_5"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2052.5 254.55 2054.5 {Tags:["ab_verb_label","ab_verb_s_5"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2070.5 254.55 2054.5 {Tags:["ab_verb_label","ab_verb_r_5"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2061.0 254.55 2054.0 {Tags:["ab_verb_label","ab_verb_w_5"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 1987.5 {Tags:["ab_verb_label","ab_verb_m_6"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 1987.5 {Tags:["ab_verb_label","ab_verb_l_6"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 2007.5 {Tags:["ab_verb_label","ab_verb_s_6"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 2007.5 {Tags:["ab_verb_label","ab_verb_r_6"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2061.0 254.55 1997.0 {Tags:["ab_verb_label","ab_verb_w_6"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 1939.5 {Tags:["ab_verb_label","ab_verb_m_7"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 1939.5 {Tags:["ab_verb_label","ab_verb_l_7"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 1959.5 {Tags:["ab_verb_label","ab_verb_s_7"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 1959.5 {Tags:["ab_verb_label","ab_verb_r_7"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2061.0 254.55 1957.0 {Tags:["ab_verb_label","ab_verb_w_7"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 1891.5 {Tags:["ab_verb_label","ab_verb_m_8"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 1891.5 {Tags:["ab_verb_label","ab_verb_l_8"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2051.5 254.55 1911.5 {Tags:["ab_verb_label","ab_verb_s_8"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2071.5 254.55 1911.5 {Tags:["ab_verb_label","ab_verb_r_8"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2061.0 254.55 1901.0 {Tags:["ab_verb_label","ab_verb_w_8"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2099.5 254.55 1891.5 {Tags:["ab_verb_label","ab_verb_m_9"],text:'{"text":"摸","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2119.5 254.55 1891.5 {Tags:["ab_verb_label","ab_verb_l_9"],text:'{"text":"听","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2099.5 254.55 1911.5 {Tags:["ab_verb_label","ab_verb_s_9"],text:'{"text":"说","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2119.5 254.55 1911.5 {Tags:["ab_verb_label","ab_verb_r_9"],text:'{"text":"读","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute in minecraft:overworld run summon minecraft:text_display 2109.0 254.55 1905.0 {Tags:["ab_verb_label","ab_verb_w_9"],text:'{"text":"等","color":"gray"}',background:0,alignment:"center",billboard:"center",line_width:100,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.55f,0.55f,0.55f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
# B10 投词祭坛：奇遇房祭坛前的 interaction 命中箱（右键投词，进度 abyss:altar_offer）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_altar_int]
execute in minecraft:overworld run summon minecraft:interaction 2057.0 252.0 1949.5 {Tags:["ab_altar_int"],width:1.8f,height:2.8f,response:1b}
# C4 W1 图鉴书架：旧 camp 南墙 (1862,252,2103) interaction 命中箱（右键打开图鉴，进度 abyss:codex_open）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_codex_int]
execute in minecraft:overworld run summon minecraft:interaction 1862.0 252.0 2103.0 {Tags:["ab_codex_int"],width:1.0f,height:1.0f,response:1b}
# C4 W3 日晷：旧 camp 南墙 (1876,252,2103) 的 interaction 命中箱（先 kill 同 tag 再 summon；右键 → 进度 abyss:daily_open → daily/show）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_daily_int]
execute in minecraft:overworld run summon minecraft:interaction 1876.5 252.0 2103.5 {Tags:["ab_daily_int"],width:1.6f,height:2.4f,response:1b}
# C4 W2 觉醒祭坛：旧 camp 南墙 interaction 命中箱（右键 → unlock/show，进度 abyss:unlock_open）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_unlock_int]
execute in minecraft:overworld run summon minecraft:interaction 1869.0 252.0 2103.0 {Tags:["ab_unlock_int"],width:1.8f,height:2.8f,response:1b}
# C4 W2 契约祭坛：旧 camp 中轴 interaction 命中箱（右键 → contract/show，进度 abyss:contract_open）
execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_contract_int]
execute in minecraft:overworld run summon minecraft:interaction 1869.0 252.0 2097.0 {Tags:["ab_contract_int"],width:1.8f,height:2.8f,response:1b}
