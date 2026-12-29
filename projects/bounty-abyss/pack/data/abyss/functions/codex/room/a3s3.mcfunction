# 图鉴房间 a3s3：清场批量解锁（与刷怪表同源；调用方守卫，条目函数无内层守卫）
execute unless entity @s[tag=ab_cx_b_abyss_lord] run function abyss:codex/entry/b_abyss_lord
execute unless entity @s[tag=ab_cx_e_pb_abyss] run function abyss:codex/entry/e_pb_abyss
execute unless entity @s[tag=ab_cx_e_ws_abyss] run function abyss:codex/entry/e_ws_abyss
execute unless entity @s[tag=ab_cx_z_zone_a3s3] run function abyss:codex/entry/z_zone_a3s3
