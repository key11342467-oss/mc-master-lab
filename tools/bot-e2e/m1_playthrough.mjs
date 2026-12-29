#!/usr/bin/env node
/**
 * m1_playthrough.mjs — M1-5: Mineflayer bot auto-plays the V4 slice, Act 1 (offline 1.20.1).
 *
 * A deliberately "player-like" client: it only uses what a human can use — chat commands
 * (/trigger ab_start, ab_pick1/2/3, ab_shop1/2/3, ab_leave, ab_abandon), WASD/sprint/jump,
 * attacks and right-click rod skill. It does NOT read server state and does NOT teleport.
 * Movement between rooms goes through the iron-gate markers (the server teleports the player
 * when a gate is touched: room/gate_tick.mcfunction, distance=..1.8).
 *
 * Round 2 (survival + coverage, after real-machine attempt 1 died in boss enrage):
 *   - combat: focus-fire target lock, effective-HP target scoring, kiting (back off after each
 *     swing / drift toward room centre near walls), strafe vs skeletons, safe golden-apple timing
 *     (only at >= 4.6 blocks from melee unless retreating; pre-eat before the boss at HP<=18);
 *   - drafts: smart priority (狂怒 > 坚壁 > 铁皮 > 不死鸟之羽 > 圣泉 > ...), --pick as fallback;
 *   - events: per-event rules (heal/gold/card choice by current HP and gold);
 *   - shop: one smart purchase (heal when HP<=15, else relic >=18g, else card >=12g) up to --shop-buy;
 *   - fork coverage: when the preferred node (event/shop) is not offered, the bot legally sends
 *     /trigger ab_abandon set 1, waits for "已离开深渊", then /trigger ab_start set 1 again
 *     (same attempt, same username; rooms visited accumulate) up to --fork-restarts times.
 *
 * Usage (see --help):
 *   node m1_playthrough.mjs --host 127.0.0.1 --port 25567 --username AbyssM1Bot --version 1.20.1 \
 *     --auto-start --pick 1 --event-pick 1 --route-prefer event --shop-buy 1 \
 *     --timeout 240000 --attempt 1 --log evidence/v4-e2e-attempt1.jsonl
 *
 * Exit codes: 0 goal (Act 2 reward title "首领已陨落"), 1 connect/startup error, 2 bad CLI,
 *             3 defeat ("深渊吞没了你"), 4 hard timeout.
 *
 * Notes for offline tests:
 *   node m1_playthrough.mjs --dump-rooms   -> prints the 10-room / gate table as JSON (no network).
 *   Room origins & gate markers mirror projects/bounty-abyss/game.json + pack world/setup.mcfunction
 *   and gen_world.py GATES (n=oz+1.5, s=oz+25.5, w=ox+1.5, e=ox+25.5).
 */
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import mineflayer from 'mineflayer';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ---------------------------------------------------------------------------------------------
// V4 slice layout (10 rooms, 27x27, interior 23x23; floor y=251, stand y=252; centre = ox+13.5)
// Room origins are the same as game.json world.rooms and pack world/setup.mcfunction.
// Gate directions are gen_world.py GATES; coordinates are the 20 ab_gate markers:
//   camp    s (1869.5, 2105.5)
//   entrance n (1917.5, 2081.5)  s (1917.5, 2105.5)
//   combat_a n (1965.5, 2081.5)  s (1965.5, 2105.5)
//   combat_b n (2013.5, 2081.5)  s (2013.5, 2105.5)
//   elite    n (2061.5, 2033.5)  s (2061.5, 2057.5)
//   rest     n (2061.5, 1985.5)  s (2061.5, 2009.5)
//   event    n (2061.5, 1937.5)  s (2061.5, 1961.5)
//   shop     n (2061.5, 1889.5)  s (2061.5, 1913.5)
//   fork     n (2061.5, 2081.5)  e (2073.5, 2093.5)  s (2061.5, 2105.5)  w (2049.5, 2093.5)
//   boss     s (2109.5, 1913.5)
// ---------------------------------------------------------------------------------------------
const ROOM_Y = 252;
const ROOM_HALF = 13.5;
const ROOM_DEFS = [
  { id: 0, name: 'camp', ox: 1856, oz: 2080, gates: ['s'] },
  { id: 1, name: 'entrance', ox: 1904, oz: 2080, gates: ['n', 's'] },
  { id: 2, name: 'combat_a', ox: 1952, oz: 2080, gates: ['n', 's'] },
  { id: 3, name: 'combat_b', ox: 2000, oz: 2080, gates: ['n', 's'] },
  { id: 4, name: 'elite', ox: 2048, oz: 2032, gates: ['n', 's'] },
  { id: 5, name: 'rest', ox: 2048, oz: 1984, gates: ['n', 's'] },
  { id: 6, name: 'event', ox: 2048, oz: 1936, gates: ['n', 's'] },
  { id: 7, name: 'shop', ox: 2048, oz: 1888, gates: ['n', 's'] },
  { id: 8, name: 'fork', ox: 2048, oz: 2080, gates: ['n', 'e', 's', 'w'] },
  { id: 9, name: 'boss', ox: 2096, oz: 1888, gates: ['s'] },
];
const GATE_OFFSETS = { n: [13.5, 1.5], s: [13.5, 25.5], w: [1.5, 13.5], e: [25.5, 13.5] };
const ROOMS = ROOM_DEFS.map((r) => {
  const cx = r.ox + 13.5;
  const cz = r.oz + 13.5;
  return {
    ...r,
    cx,
    cz,
    gateList: r.gates.map((dir) => ({
      name: `${r.name}:${dir}`,
      dir,
      x: r.ox + GATE_OFFSETS[dir][0],
      z: r.oz + GATE_OFFSETS[dir][1],
      y: ROOM_Y,
    })),
  };
});
const ROOM_BY_NAME = Object.fromEntries(ROOMS.map((r) => [r.name, r]));

const HOSTILE = new Set([
  'zombie', 'husk', 'drowned', 'zombie_villager', 'skeleton', 'stray', 'bogged', 'wither_skeleton',
  'spider', 'cave_spider', 'creeper', 'witch', 'slime', 'magma_cube', 'pillager', 'vindicator',
  'ravager', 'evoker', 'vex', 'phantom', 'blaze', 'ghast', 'wither', 'illusioner', 'guardian',
  'elder_guardian', 'silverfish', 'endermite', 'shulker', 'hoglin', 'zoglin', 'piglin_brute',
  'zombified_piglin', 'ender_dragon',
]);

const SHOP_ITEMS = {
  1: { name: '遗物盲盒', cost: 18, trigger: 'ab_shop1' },
  2: { name: '秘卷残页', cost: 12, trigger: 'ab_shop2' },
  3: { name: '疗伤药膏', cost: 10, trigger: 'ab_shop3' },
};
const FORK_TAGS = new Set(['战斗', '精英', '休整', '事件', '商店']);
const NAME_KIND = [
  ['命运岔口', 'event'],
  ['流浪商人', 'shop'],
  ['死战岔路', 'fight'],
  ['精英伏击', 'elite'],
  ['余烬营地', 'rest'],
];
const KIND_BY_TAG = { 战斗: 'fight', 精英: 'elite', 休整: 'rest', 事件: 'event', 商店: 'shop' };

// Smart draft policy (survival first): higher in this list = picked earlier.
// Card ids are pack/data/abyss/functions/card/1..28: 1狂怒 2坚壁 3铁皮 4疾风 5余震铭文 6圣泉 7聚宝
// 8饮锋者 9不动如山 10深渊契约 11不死鸟之羽 12共鸣核心 13连杀 14精算师 15箭袋 16余震专精 17赤契
// 18背水一战 19战意沸腾 20战鼓 21回响核心 22过载核心 23淬毒余波 24玻璃大炮 25拾荒者 26箭匣
// 27屠兽者 28重整旗鼓.
// Priority for the "smart" draft policy. Fist damage = 1 + 3 per Strength level, so 狂怒 (+1
// Strength) is the single biggest DPS jump (4 -> 7 -> 10 dmg); 铁皮 (resistance) is the
// biggest survival jump for the boss (7 -> ~4.2 -> ~2.27 per hit with 2 stacks). 不死鸟之羽
// (once-per-act +16 effective HP), 赤契 (permanent +1 Strength for 2g/clear), 战鼓 (Strength I
// for 8s at wave start), 坚壁 (+4 max HP / level), 圣泉 (+4 HP per clear) round out the boss kit.
const CARD_PRIORITY = [
  '狂怒', '铁皮', '不死鸟之羽', '坚壁', '圣泉', '饮锋者', '赤契', '战鼓', '不动如山', '余震铭文', '疾风',
  '战意沸腾', '背水一战', '重整旗鼓', '屠兽者', '共鸣核心', '余震专精', '回响核心',
  '过载核心', '连杀', '精算师', '聚宝', '拾荒者', '箭袋', '箭匣', '玻璃大炮', '淬毒余波', '深渊契约',
];
const CARD_RANK = Object.fromEntries(CARD_PRIORITY.map((n, i) => [n, i]));

// Per-event choice rules (verified against pack event/show/1..12): pick the option that keeps the
// run alive, then funds the shop / cards. Falls back to --event-pick when the event name is unknown.
const EVENT_PICKS = {
  赤泉: (hp) => (hp < 20 ? 1 : 3),                          // 1=heal 8 (-5g, free if broke); 3=leave
  篝火休息: (hp, gold) => (hp < 20 ? 1 : (gold >= 6 ? 2 : 3)), // 1=heal 8; 2=6g -> card; 3=leave
  神秘祭坛: (hp, gold) => (hp >= 17 ? 1 : (gold >= 6 ? 2 : 3)), // 1=-8HP -> card; 2=-6g -> 2 marks
  老兵旧物: (hp) => (hp >= 16 ? 1 : 2),                    // 1=relic -4HP; 2=+12g
  受伤的冒险者: (hp, gold) => (hp >= 18 ? 2 : (gold >= 8 ? 1 : 3)), // 2=+12g -4HP; 1=8g -> 3 marks
  失落宝箱: (hp) => (hp >= 17 ? 1 : (hp >= 13 ? 2 : 3)),   // 1=60% 15g+mark / 40% -4HP; 2=-4HP +8g
  迷雾宝箱: (hp, gold) => (hp >= 18 ? 1 : (gold >= 5 ? 2 : 3)), // 1=70% relic / 30% -8HP; 2=-5g -> 2 marks
  石碑低语: (hp) => (hp >= 16 ? 1 : 2),                    // 1=50% 4 marks / 50% -4HP; 2=+8g
  悬赏告示: (hp, gold) => (hp >= 17 ? 1 : (gold >= 6 ? 2 : 3)), // 1=+12g -4HP; 2=60% +18g / 40% -6g
  深渊回响: (hp, gold, marks) => (marks >= 3 ? 1 : 2),     // 1=50% card / 50% -2 marks; 2=+4g
  荆棘之门: (hp, gold) => (hp >= 18 ? 1 : (gold >= 10 ? 2 : 3)), // 1=-8HP +16g; 2=10g -> 3 marks
  赌徒骰子: (hp, gold) => (gold >= 5 ? 2 : 3),             // 2=5g stake: 50% +10g / 50% -5g (+2.5 EV)
};
function eventPickFor(name, hp, gold, fallback, marks = 0) {
  const rule = EVENT_PICKS[name];
  if (rule) {
    try {
      const v = Number(rule(hp ?? 20, gold ?? 0, marks ?? 0));
      if ([1, 2, 3].includes(v)) return { slot: v, policy: 'smart', reason: `event_${name}` };
    } catch { /* fall through */ }
  }
  return { slot: fallback, policy: 'fallback', reason: name ? `event_unknown_${name}` : 'event_unknown' };
}
function parseEventName(text) {
  // event/show/N.mcfunction sends the name as its own line "【赤泉】" (exact, nothing else).
  const m = text.match(/^【\s*([^】]{1,14}?)\s*】$/);
  return m ? m[1] : null;
}
/** Current event name: the active event's own name, else the recently seen pending "【...】" line. */
function currentEventName() {
  if (state.event.name) return state.event.name;
  const pe = state.pendingEvent;
  if (pe && pe.name && Date.now() - pe.at <= 10000) return pe.name;
  return '';
}
function parseDraftOffer(text) {
  const m = text.match(/\[\s*([123])\s*\]\s*([^\s·•]{1,10}?)\s*[·•]\s*(普通|稀有|史诗)/);
  return m ? { slot: Number(m[1]), name: m[2], rarity: m[3] } : null;
}

const SOUND_PACKETS = new Set(['sound_effect', 'entity_sound_effect', 'named_sound_effect']);
const ACTIONBAR_PACKETS = new Set(['action_bar', 'set_action_bar_text']);
const RAW_SB_PACKETS = new Set(['scoreboard_objective', 'scoreboard_score', 'scoreboard_display_objective']);

const HELP = `
m1_playthrough.mjs — M1-5 V4 Act-1 auto-playthrough bot (Mineflayer 4.x, offline 1.20.1)

Options:
  --host <ip>            server host (default 127.0.0.1)
  --port <port>          server port (default 25567)
  --username <name>      bot username, <=16 chars (default AbyssM1Bot)
  --version <ver>        protocol version (default 1.20.1)
  --auto-start           send /trigger ab_start set 1 after spawn (default off: wait for stdin "start")
  --pick <1|2|3>         fallback draft choice when no known card is offered (default 1)
  --draft-policy <smart|fixed>  smart = pick highest-priority survival card (default smart); fixed = --pick
  --event-pick <1|2|3>   fallback event choice when the event name is unknown (default 1)
  --route-prefer <event|shop|any|fight|elite|rest>  fork preference (default event: event > shop > slot 1;
                         if the preferred node is not offered the bot legally abandons + restarts the run)
  --fork-restarts <0..10>  max legal abandon+restart rerolls per attempt to hunt the preferred fork node
                         (default 2; 0 = accept any offer). Each reroll replays combat_a+combat_b (~30s
                         and a fresh death risk), so 2 bounds an attempt well under the driver timeout;
                         the driver's adaptive attempts cover a preferred node that was still missed.
  --shop-buy <0..3>      max shop items to buy: 1 = best single item (default 1), 2/3 = up to N items, 0 = none
  --timeout <ms>         hard runtime limit in ms (default 240000; values <1000 are treated as seconds, m0 compat)
  --max-runtime-ms <ms>  alias for --timeout in ms
  --attempt <n>          attempt number stamped on every JSONL event/summary (default 1)
  --linger <sec>         stay online after goal/defeat for driver cleanup (default 6)
  --log <path>           append JSONL events to this file (stdout always mirrors JSONL)
  --swing-ms <ms>        attack interval (default 550)
  --radius <blocks>      attack reach (default 2.9)
  --stop-dist <blocks>   stop approaching target at this distance (default 1.7)
  --aggro <blocks>       target search radius (default 28)
  --heal-at <hp>         eat golden apple at or below this health (default 15)
  --no-skill             never cast the fishing-rod skill
  --no-heal              never eat golden apples
  --dump-rooms           print the room/gate table as JSON and exit (offline, no network)
  --help                 show this help

Walking: on title "前路已开" / actionbar hint containing "铁栅门" / chat gate text the bot enters
walk mode: it finds the room it is in (nearest origin, |dx|,|dz| <= 13.5), targets the nearest
gate marker of that room, looks at it and walks forward+sprint. The server teleports the player
when within 1.8 blocks of any ab_gate marker; the bot detects the room change from its own
coordinates and records a "teleport" event. Stuck (1.2s, <0.6 blocks moved) -> jump + strafe,
then via-centre, then alternate gate. No pathfinder / no RCON / no reading of server scores.

Combat: focus fire (locks the current target while it lives; closes on the lowest effective-HP
mob first, ravagers last), kites: retreats for ~0.3-0.45s after each swing and drifts toward the
room centre when near a wall, strafes against skeletons, and eats golden apples only when safe
(>= 4.6 blocks from any melee mob) or while retreating; pre-eats before the boss at HP <= 18.
The rod skill is cast whenever non-ravager mobs are within 4 blocks (it hits everything soft).

Route/event/shop:
  - fork ("岔路"): parse offer lines "[ 1 ] 【事件】命运岔口 [ 选择 ]" and pick by --route-prefer.
    If the preferred node (event/shop/fight/elite/rest) is not offered and --fork-restarts remains,
    the bot uses the in-game abandon: /trigger ab_abandon set 1 -> title "已离开深渊" -> wait ->
    /trigger ab_start set 1 (new run from the entrance, same attempt/username, rooms accumulate).
  - event ("奇遇"): read the 【event name】 line and choose by a survival/gold rule (赤泉 heal,
    篝火休息 rest, 神秘祭坛/老兵旧物/迷雾宝箱 relic when HP is high, 石碑低语 safe gold, ...);
    unknown events fall back to --event-pick.
  - shop ("流浪商人"): wait 1.5s -> buy up to --shop-buy items (smart: heal when HP<=15, else
    relic >= 18g, else card >= 12g) -> wait -> /trigger ab_leave set 1. Insufficient gold is
    recorded, never retried. Shop triggers: ab_shop1 (遗物盲盒 18g), ab_shop2 (秘卷残页 12g),
    ab_shop3 (疗伤药膏 10g), ab_leave (离开商店).
  - drafts: smart card priority 狂怒 > 坚壁 > 铁皮 > 不死鸟之羽 > 圣泉 > ... ; fallback --pick.
  - driver assist hints via tellraw "[驱动] ..." (gate / leave shop) are honored; the driver logs them.

Events (JSONL, one object per line, every record has t/attempt/type):
  ready login spawn message title actionbar walk_start walk_door walk_gate walk_stuck walk_cancel
  walk_deferred teleport fight_start kill clear pick draft_offer route_pick event_pick fork_open
  fork_abandon fork_timeout event_open run_restart start_sent shop_enter shop_buy shop_insufficient
  shop_leave shop_left_confirm goal_reached defeat timeout shutdown summary
  (plus status/sound/hud/assist/start_*/heal_*/combat_jump diagnostics).
`;

// ---------------------------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------------------------
function parseArgs(argv) {
  const cfg = {
    host: '127.0.0.1', port: 25567, username: 'AbyssM1Bot', version: '1.20.1',
    timeoutMs: 240000, log: null, attempt: 1, autoStart: false, pick: 1, eventPick: 1,
    routePrefer: 'event', shopBuy: 1, linger: 6, swingMs: 380, radius: 2.9, stopDist: 1.7,
    aggro: 28, healAt: 15, skill: true, heal: true, dumpRooms: false, help: false,
    forkRestarts: 2, draftPolicy: 'smart',
  };
  const need = (i, name) => {
    if (i + 1 >= argv.length) throw new Error(`missing value for ${name}`);
    return argv[i + 1];
  };
  const intIn = (v, name, lo, hi) => {
    const n = Number(v);
    if (!Number.isFinite(n) || n < lo || n > hi) throw new Error(`${name} must be an integer in ${lo}..${hi} (got ${v})`);
    return Math.floor(n);
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    switch (a) {
      case '--host': cfg.host = need(i, a); i++; break;
      case '--port': cfg.port = intIn(need(i, a), a, 1, 65535); i++; break;
      case '--username': cfg.username = need(i, a); i++; break;
      case '--version': cfg.version = need(i, a); i++; break;
      case '--log': cfg.log = need(i, a); i++; break;
      case '--pick': cfg.pick = intIn(need(i, a), a, 1, 3); i++; break;
      case '--event-pick': cfg.eventPick = intIn(need(i, a), a, 1, 3); i++; break;
      case '--route-prefer': {
        const v = need(i, a);
        if (!['event', 'shop', 'any', 'fight', 'elite', 'rest'].includes(v)) throw new Error(`${a} must be event|shop|any|fight|elite|rest (got ${v})`);
        cfg.routePrefer = v; i++; break;
      }
      case '--fork-restarts': cfg.forkRestarts = intIn(need(i, a), a, 0, 10); i++; break;
      case '--draft-policy': {
        const v = need(i, a);
        if (!['smart', 'fixed'].includes(v)) throw new Error(`${a} must be smart|fixed (got ${v})`);
        cfg.draftPolicy = v; i++; break;
      }
      case '--shop-buy': cfg.shopBuy = intIn(need(i, a), a, 0, 3); i++; break;
      case '--attempt': cfg.attempt = intIn(need(i, a), a, 1, 999); i++; break;
      case '--linger': cfg.linger = intIn(need(i, a), a, 1, 60); i++; break;
      case '--timeout': {
        const n = intIn(need(i, a), a, 1, 86400000);
        cfg.timeoutMs = n < 1000 ? n * 1000 : n; // m0 compat: seconds -> ms
        i++; break;
      }
      case '--timeout-ms': case '--max-runtime-ms':
        cfg.timeoutMs = intIn(need(i, a), a, 1000, 86400000); i++; break;
      case '--swing-ms': cfg.swingMs = intIn(need(i, a), a, 100, 5000); i++; break;
      case '--radius': cfg.radius = Number(need(i, a)); i++; break;
      case '--stop-dist': cfg.stopDist = Number(need(i, a)); i++; break;
      case '--aggro': cfg.aggro = Number(need(i, a)); i++; break;
      case '--heal-at': cfg.healAt = intIn(need(i, a), a, 1, 20); i++; break;
      case '--auto-start': cfg.autoStart = true; break;
      case '--no-skill': cfg.skill = false; break;
      case '--no-heal': cfg.heal = false; break;
      case '--dump-rooms': cfg.dumpRooms = true; break;
      case '--help': case '-h': cfg.help = true; break;
      default: throw new Error(`unknown option: ${a}`);
    }
  }
  if (!cfg.username || cfg.username.length > 16) throw new Error('--username must be 1..16 chars (Minecraft limit)');
  if (!/^[A-Za-z0-9_]+$/.test(cfg.username)) throw new Error('--username must be [A-Za-z0-9_]+');
  if (!Number.isFinite(cfg.radius) || cfg.radius < 1 || cfg.radius > 6) throw new Error('--radius out of range');
  if (!Number.isFinite(cfg.stopDist) || cfg.stopDist < 0.5 || cfg.stopDist > 6) throw new Error('--stop-dist out of range');
  if (!Number.isFinite(cfg.aggro) || cfg.aggro < 4 || cfg.aggro > 64) throw new Error('--aggro out of range');
  return cfg;
}

let cfg;
try {
  cfg = parseArgs(process.argv.slice(2));
} catch (e) {
  process.stderr.write(`m1_playthrough: ${e.message}\n\n${HELP}\n`);
  process.exit(2);
}
if (cfg.help) { process.stdout.write(HELP + '\n'); process.exit(0); }
if (cfg.dumpRooms) {
  const rooms = ROOMS.map((r) => ({
    id: r.id, name: r.name, ox: r.ox, oz: r.oz, cx: r.cx, cz: r.cz,
    gates: r.gateList.map((g) => ({ name: g.name, dir: g.dir, x: g.x, z: g.z })),
  }));
  process.stdout.write(JSON.stringify({ room_y: ROOM_Y, room_half: ROOM_HALF, rooms }, null, 2) + '\n');
  process.exit(0);
}

// ---------------------------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------------------------
const round2 = (v) => Math.round(Number(v) * 100) / 100;
const posObj = (p) => (p ? { x: round2(p.x), y: round2(p.y), z: round2(p.z) } : null);
const clean = (raw) => String(raw ?? '').replace(/§./g, '').replace(/\s+/g, ' ').trim();
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function roomAt(pos) {
  if (!pos) return null;
  let best = null;
  let bestD = Infinity;
  for (const r of ROOMS) {
    const dx = Math.abs(pos.x - r.cx);
    const dz = Math.abs(pos.z - r.cz);
    if (dx <= ROOM_HALF + 0.6 && dz <= ROOM_HALF + 0.6) {
      const d = Math.hypot(dx, dz);
      if (d < bestD) { bestD = d; best = r; }
    }
  }
  return best;
}
function nearestGate(room, pos) {
  if (!room || !pos) return { gate: null, dist: Infinity };
  let best = null;
  let bestD = Infinity;
  for (const g of room.gateList) {
    const d = Math.hypot(pos.x - g.x, pos.z - g.z);
    if (d < bestD) { bestD = d; best = g; }
  }
  return { gate: best, dist: bestD };
}

// ---------------------------------------------------------------------------------------------
// Runtime state
// ---------------------------------------------------------------------------------------------
let bot = null;
let rl = null;
const state = {
  mode: 'connecting', // connecting -> running -> goal|defeat -> done
  bornAt: Date.now(),
  exiting: false, exitCode: null,
  goal: false, defeat: false, dead: false,
  startAt: 0, startRetries: 0, lastStartRetryAt: 0, started: false, pendingStart: false,
  goalAt: 0, defeatAt: 0, goalEvidence: null, defeatEvidence: null, minHealth: 20,
  spawnedOnce: false, roomInitialized: false, room: null,
  visited: new Set(), roomTrail: [],
  kills: 0, targetId: null, lastTargetId: null, lastTargetName: null, fighting: false,
  swings: 0, lastAimAt: 0, nextSwingAt: 0, nextSkillAt: 0, nextHealAt: 0,
  eating: false, skillBusy: false, lastHealAt: 0,
  lastTitle: '', lastSubtitle: '', titles: [], messages: 0, actionbars: 0, lastActionbar: null,
  actionbarSamples: [],
  fork: { active: false, offers: new Map(), openedAt: 0, timer: null },
  event: { active: false, openedAt: 0, timer: null, name: '' },
  pendingEvent: { name: '', at: 0 },
  draft: { active: false, offers: new Map(), openedAt: 0 },
  draftPicks: [],
  combat: {
    retreatUntil: 0, strafeDir: 1, nextStrafeAt: 0, eatPending: false, eatPendingAt: 0,
    bossIntroUntil: 0, applesEaten: 0, combatJumps: 0, retreats: 0, lastPos: null, progressAt: 0,
  },
  forkRestarts: 0, forkAbandons: [], runStarts: 0,
  abandoning: false, abandonAt: 0, abandonReason: '', restartAt: 0,
  shop: {
    seq: false, active: false, enteredAt: 0, lastLeaveAt: 0, forceLeave: false, policy: 'smart',
    inflight: null, buys: [], boughtSlots: new Set(), leaves: 0, insufficientMsgs: 0, enterCount: 0,
  },
  routePicks: [], eventPicks: [], pickCount: 0, lastPick: { kind: '', slot: 0, at: 0 },
  pickTimers: { draft: null, route: null, event: null },
  shopLeaves: [],
  hud: { title: '', lines: [], gold: null, hp: null, marks: null, relics: null, maxRelics: null, kills: null, act: null, stage: null },
  hudLastLinesKey: '', hudLastEmitAt: 0, hudTimer: null, lastHudPoll: 0,
  goldHistory: [],
  sounds: { total: 0, custom: {}, vanilla: {}, firstAt: 0, lastAt: 0, emitted: 0 },
  walk: {
    active: false, wanted: false, wantedReason: '', roomId: null, gate: null, gateDist: null,
    phase: 'gate', startedAt: 0, lastProgressAt: 0, lastPos: null, retries: 0, stuck: 0,
    stuckTotal: 0, gatesReached: 0, teleports: 0, gateReachedAt: 0, lastLookAt: 0,
    lastStuckEmitAt: 0, deferredEmittedAt: 0, noRoomAt: 0, enterReason: '',
  },
  walkStarts: 0, assistCount: 0, deathTimer: null, lingerTimer: null,
  lastStatusAt: 0,
  controls: {},
  timers: { main: null, walk: null, timeout: null, connect: null, jump: null },
};

function emit(type, data = {}) {
  const rec = { t: new Date().toISOString(), attempt: cfg.attempt, type, ...data };
  const line = JSON.stringify(rec);
  try { if (cfg.log) fs.appendFileSync(cfg.log, line + '\n'); } catch { /* ignore log errors */ }
  try { process.stdout.write(line + '\n'); } catch { /* ignore */ }
  return rec;
}

function recentTexts(n = 8) {
  return state.titles.slice(-n).map((t) => `${t.kind}:${t.text}`);
}

// ---------------------------------------------------------------------------------------------
// Movement controls (single place so walk mode and combat mode cannot fight each other)
// ---------------------------------------------------------------------------------------------
function ctrl(name, value) {
  if (!bot) return;
  if (state.controls[name] === value) return;
  state.controls[name] = value;
  try { bot.setControlState(name, value); } catch { /* bot may be closing */ }
}
function clearControls() {
  for (const k of ['forward', 'sprint', 'jump', 'left', 'right', 'sneak']) ctrl(k, false);
}
function jumpFor(ms) {
  ctrl('jump', true);
  clearTimeout(state.timers.jump);
  state.timers.jump = setTimeout(() => { ctrl('jump', false); }, ms);
}
function setMove(forward, opts = {}) {
  ctrl('forward', !!forward);
  if (opts.sprint !== undefined) ctrl('sprint', !!opts.sprint);
  if (!forward) ctrl('sprint', false);
}

// ---------------------------------------------------------------------------------------------
// Entities / inventory / HUD / sounds
// ---------------------------------------------------------------------------------------------
function hostiles(maxDist = 40) {
  const out = [];
  const p = bot?.entity?.position;
  if (!p || !bot?.entities) return out;
  for (const id in bot.entities) {
    const e = bot.entities[id];
    if (!e || e === bot.entity || !HOSTILE.has(e.name) || e.dead) continue;
    const d = Math.hypot(e.position.x - p.x, e.position.z - p.z);
    if (d <= maxDist) out.push({ e, d });
  }
  out.sort((a, b) => a.d - b.d);
  return out;
}
function countHostiles(maxDist = 40) { return hostiles(maxDist).length; }
// combat targeting: focus fire — lock the current target while it lives, otherwise close on the
// lowest effective-HP mob first (ranged mobs are slightly deprioritised; ravagers are last).
const RANGED = new Set(['skeleton', 'stray', 'bogged', 'pillager', 'witch', 'blaze', 'ghast', 'evoker', 'phantom', 'shulker', 'guardian', 'elder_guardian', 'wither']);
const MELEE = new Set(['zombie', 'husk', 'drowned', 'zombie_villager', 'spider', 'cave_spider', 'ravager', 'vindicator', 'hoglin', 'zoglin', 'piglin_brute', 'wither_skeleton', 'silverfish', 'endermite', 'vex', 'slime', 'magma_cube', 'creeper', 'iron_golem', 'wolf', 'ender_dragon']);
const DEFAULT_HP = { zombie: 20, husk: 24, drowned: 20, skeleton: 16, stray: 20, spider: 14, cave_spider: 12, magma_cube: 16, slime: 16, ravager: 80, witch: 26, pillager: 24, vindicator: 24, evoker: 24 };
function combatThreats(maxDist = 12) { return hostiles(maxDist).filter((h) => MELEE.has(h.e.name) || RANGED.has(h.e.name)); }
function nearestMeleeDist() {
  const hs = combatThreats(13).filter((h) => MELEE.has(h.e.name));
  return hs.length ? hs[0].d : Infinity;
}
function targetScore(h) {
  const e = h.e;
  const hp = Number.isFinite(e.health) ? e.health : (DEFAULT_HP[e.name] ?? 20);
  let s = h.d + hp * 0.18;
  if (RANGED.has(e.name)) s += 3.2;
  if (e.name === 'ravager') s -= 30; // boss room: burn the ravager; ignore the enrage husks
  if (e.name === 'zombie' || e.name === 'husk' || e.name === 'drowned' || e.name === 'zombie_villager') s -= 0.4;
  return s;
}
function pickTarget() {
  const hs = hostiles(Math.max(64, cfg.aggro));
  if (!hs.length) return null;
  if (state.targetId != null) {
    const cur = hs.find((x) => x.e.id === state.targetId);
    if (cur && cur.d <= 15) return cur.e;
  }
  hs.sort((a, b) => targetScore(a) - targetScore(b));
  return hs[0].e;
}
function inventorySummary() {
  try {
    return bot.inventory.items().map((i) => ({ name: i.name, count: i.count, slot: i.slot }));
  } catch { return []; }
}
/** Returns a hotbar index 0..8 for the first matching item, or -1. */
function countItem(name) {
  try {
    if (!bot?.inventory) return 0;
    const names = name === 'golden_apple' ? ['golden_apple', 'enchanted_golden_apple'] : [name];
    return bot.inventory.items().filter((i) => names.includes(i.name)).reduce((n, i) => n + (i.count || 0), 0);
  } catch { return 0; }
}
function findHotbarSlot(name) {
  if (!bot?.inventory) return -1;
  try {
    const items = bot.inventory.items();
    const names = name === 'golden_apple' ? ['golden_apple', 'enchanted_golden_apple'] : [name];
    for (const n of names) {
      const it = items.find((i) => i.name === n);
      if (it) {
        if (it.slot >= 36 && it.slot <= 44) return it.slot - 36;
        if (it.slot >= 0 && it.slot <= 8) return it.slot;
      }
    }
  } catch { /* ignore */ }
  return -1;
}
function heldName() {
  try { return bot?.heldItem?.name ?? null; } catch { return null; }
}
function resolveSoundName(id) {
  try {
    const reg = bot?.registry;
    const candidates = [reg?.soundsArray, reg?.sounds, reg?.soundsByName];
    for (const c of candidates) {
      if (!c) continue;
      const vals = Array.isArray(c) ? c : Object.values(c);
      const hit = vals.find((v) => v && (v.id === id || Number(v.id) === Number(id)));
      if (hit?.name) return hit.name;
    }
  } catch { /* ignore */ }
  return `id:${id}`;
}
function soundNameFromPacket(packetName, data) {
  try {
    if (packetName === 'named_sound_effect') return String(data?.soundName ?? data?.name ?? data?.sound ?? '');
    const snd = data?.sound;
    if (snd && typeof snd === 'object') {
      if (typeof snd?.data?.soundName === 'string') return snd.data.soundName;
      if (typeof snd?.soundName === 'string') return snd.soundName;
      const id = snd?.soundId ?? snd?.id;
      if (id != null) return resolveSoundName(id);
    }
    if (typeof data?.soundName === 'string') return data.soundName;
    if (data?.soundId != null) return resolveSoundName(data.soundId);
  } catch { /* ignore */ }
  return '';
}
function noteSound(packetName, data) {
  const name = soundNameFromPacket(packetName, data);
  if (!name || name === 'id:undefined') return;
  const now = Date.now();
  const s = state.sounds;
  s.total++;
  if (!s.firstAt) s.firstAt = now;
  s.lastAt = now;
  if (/^bounty_abyss[:./]/.test(name)) {
    s.custom[name] = (s.custom[name] || 0) + 1;
    if (s.emitted < 80) { s.emitted++; emit('sound', { name, packet: packetName, custom: true, volume: data?.volume ?? null, pitch: data?.pitch ?? null }); }
  } else {
    s.vanilla[name] = (s.vanilla[name] || 0) + 1;
  }
}
function topN(obj, n) {
  return Object.entries(obj || {}).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => ({ name: k, count: v }));
}

// ---- raw sidebar tracker (independent of mineflayer's scoreboard plugin) ---------------------
// M1-4 evidence: the sidebar is updated by `scoreboard players set` on fake players. Tracking the
// 1.20.1 scoreboard packets ourselves keeps HUD lines/gold reliable even if the plugin's item
// accessors throw or lag behind the HUD update burst.
const RAW_SB = { objs: new Map(), sidebarName: null, packets: 0 };
function noteRawSidebar(packetName, data) {
  try {
    if (packetName === 'scoreboard_objective') {
      RAW_SB.packets++;
      const dt = data.displayText ?? data.displayName ?? '';
      if (data.action === 0) RAW_SB.objs.set(data.name, { title: dt, items: new Map() });
      else if (data.action === 1) RAW_SB.objs.delete(data.name);
      else if (data.action === 2) { const o = RAW_SB.objs.get(data.name); if (o) o.title = dt || o.title; }
      scheduleHudCapture();
    } else if (packetName === 'scoreboard_score') {
      RAW_SB.packets++;
      if (data.action === 1) {
        // 1.20.1 "scoreboard players reset * <obj>" sends per-holder removals with scoreName: "" —
        // remove the item from every tracked objective (or the named one when scoreName is set).
        if (data.scoreName && RAW_SB.objs.has(data.scoreName)) RAW_SB.objs.get(data.scoreName).items.delete(data.itemName);
        else for (const o of RAW_SB.objs.values()) o.items.delete(data.itemName);
        scheduleHudCapture();
        return;
      }
      const o = RAW_SB.objs.get(data.scoreName);
      if (o) {
        o.items.set(data.itemName, data.value);
        scheduleHudCapture();
      }
    } else if (packetName === 'scoreboard_display_objective') {
      RAW_SB.packets++;
      if (data.position === 1) RAW_SB.sidebarName = data.name;
      else if (RAW_SB.sidebarName === data.name) RAW_SB.sidebarName = null;
      scheduleHudCapture();
    }
  } catch { /* ignore */ }
}
// Flatten a chat component / JSON string / plain text into bare display text (for raw HUD packets).
function chatText(raw) {
  try {
    if (raw == null) return '';
    let v = raw;
    if (typeof v === 'string') {
      const t = v.trim();
      if (t.startsWith('{') || t.startsWith('[')) {
        try { v = JSON.parse(t); } catch { return clean(t); }
      } else {
        return clean(t);
      }
    }
    if (typeof v === 'string') return clean(v);
    if (Array.isArray(v)) return v.map(chatText).join('');
    if (typeof v === 'object') {
      let s = typeof v.text === 'string' ? v.text : '';
      if (Array.isArray(v.extra)) s += v.extra.map(chatText).join('');
      return s;
    }
    return clean(String(v));
  } catch { return ''; }
}
function rawSidebar() {
  try {
    const o = RAW_SB.sidebarName ? RAW_SB.objs.get(RAW_SB.sidebarName) : null;
    if (!o) return null;
    const items = [...o.items.entries()].sort((a, b) => b[1] - a[1]).map(([name]) => name);
    return { title: chatText(o.title), lines: items.map((n) => clean(n)).filter(Boolean) };
  } catch { return null; }
}

function scheduleHudCapture() {
  if (state.hudTimer || state.exiting) return;
  state.hudTimer = setTimeout(() => { state.hudTimer = null; captureHud(); }, 70);
}
function captureHud(force = false) {
  const sb = bot?.scoreboard?.sidebar;
  const raw = rawSidebar();
  let title = '';
  let lines = [];
  if (raw && (raw.title || raw.lines.length)) {
    title = raw.title;
    lines = raw.lines;
    // raw packet title field may differ across protocol builds; fall back to the plugin title
    if (!title && sb) { try { title = clean(sb.title?.toString?.() ?? sb.title ?? ''); } catch { /* ignore */ } }
  } else if (sb) {
    try { title = clean(sb.title?.toString?.() ?? sb.title ?? ''); } catch { /* ignore */ }
    try {
      const items = Array.isArray(sb.items) ? sb.items : (sb.items ? Object.values(sb.items) : []);
      const sorted = [...items].sort((a, b) => (b?.value ?? 0) - (a?.value ?? 0));
      const out = [];
      for (const it of sorted) {
        try {
          // 1.20.1: the fake-player name IS the rendered line (§-coded); displayName may throw.
          let disp = clean(it?.name ?? '');
          if (!disp) disp = clean(it?.displayName?.toString?.() ?? '');
          if (disp) out.push(disp);
        } catch { /* skip one bad item, keep the rest */ }
      }
      lines = out;
    } catch { /* ignore */ }
  } else {
    return;
  }
  if (title && title.includes('悬赏深渊')) state.started = true;
  const key = lines.join('|');
  if (!force && key === state.hudLastLinesKey && title === state.hud.title) return;
  state.hudLastLinesKey = key;
  const h = state.hud;
  h.title = title;
  h.lines = lines;
  for (const line of lines) {
    let m;
    if ((m = line.match(/金币\s*(\d+)/))) h.gold = Number(m[1]);
    if ((m = line.match(/生命\s*(\d+)/))) h.hp = Number(m[1]);
    if ((m = line.match(/印记\s*(\d+)/))) h.marks = Number(m[1]);
    if ((m = line.match(/遗物\s*(\d+)\s*\/\s*(\d+)/))) { h.relics = Number(m[1]); h.maxRelics = Number(m[2]); }
    if ((m = line.match(/连杀\s*(\d+)/))) h.kills = Number(m[1]);
    if ((m = line.match(/第\s*(\d+)\s*幕\s*[·.]?\s*(\d+)\s*阶段/))) { h.act = Number(m[1]); h.stage = Number(m[2]); }
  }
  if (h.gold != null) {
    const last = state.goldHistory[state.goldHistory.length - 1];
    if (!last || last.gold !== h.gold) state.goldHistory.push({ at_ms: Date.now() - state.bornAt, gold: h.gold });
  }
  const now = Date.now();
  if (force || now - state.hudLastEmitAt > 200) {
    state.hudLastEmitAt = now;
    emit('hud', {
      title, lines, gold: h.gold, hp: h.hp, marks: h.marks, relics: h.relics,
      max_relics: h.maxRelics, kills: h.kills, act: h.act, stage: h.stage,
    });
  }
}

// ---------------------------------------------------------------------------------------------
// Chat / title / actionbar text handling
// ---------------------------------------------------------------------------------------------
function sendChat(text, via) {
  emit('send_chat', { text, via });
  try { bot.chat(text); return true; } catch (e) { emit('chat_error', { text, error: String(e?.message || e) }); return false; }
}

// ---- pick prompts (drafts, forks, events) ---------------------------------------------------
function notePrompt(text, source) {
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
  const hasTrigger = /\/trigger\s+ab_pick/.test(text);
  const clickPrompt = text.includes('点击') && text.includes('[ 选择 ]');
  if (!hasTrigger && !clickPrompt) return;
  let kind = 'draft';
  if (text.includes('选择道路')) kind = 'route';
  else if (text.includes('做出选择')) kind = 'event';
  else if (text.includes('选择秘卷')) kind = 'draft';
  else if (state.fork.active) kind = 'route';
  else if (state.event.active) kind = 'event';
  state.started = true;
  schedulePick(kind, source, text);
}
function schedulePick(kind, source, promptText) {
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
  if (state.shop.seq) return;
  const now = Date.now();
  if (state.lastPick.kind === kind && now - state.lastPick.at < 1400) return;
  if (state.pickTimers[kind]) return;
  const delay = kind === 'route' ? 320 : 260;
  state.pickTimers[kind] = setTimeout(() => {
    state.pickTimers[kind] = null;
    doPick(kind, source, promptText || '');
  }, delay);
}
function parseForkOffer(text) {
  const m = text.match(/\[\s*([123])\s*\]\s*【\s*([^】]{1,8}?)\s*】\s*([^\s\[\]【】]{1,24})/);
  if (m && FORK_TAGS.has(m[2])) return { slot: Number(m[1]), tag: m[2], name: m[3] };
  for (const [nm, kind] of NAME_KIND) {
    const mm = text.match(new RegExp(`\\[\\s*([123])\\s*\\]\\s*${nm}`));
    if (mm) {
      const tag = kind === 'event' ? '事件' : kind === 'shop' ? '商店' : kind === 'fight' ? '战斗' : kind === 'elite' ? '精英' : '休整';
      return { slot: Number(mm[1]), tag, name: nm };
    }
  }
  return null;
}
function openFork(reason) {
  const f = state.fork;
  if (f.active) return;
  f.active = true;
  f.offers = new Map();
  f.openedAt = Date.now();
  clearTimeout(f.timer);
  f.timer = setTimeout(() => {
    if (!f.active || state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
    if (state.lastPick.kind === 'route' && Date.now() - state.lastPick.at < 3000) return;
    emit('fork_timeout', { offers: [...f.offers.values()], position: posObj(bot?.entity?.position), room: state.room?.name ?? null });
    schedulePick('route', 'fork_fallback', '');
  }, 1800);
  emit('fork_open', { reason, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
  state.started = true;
}
function openEvent(reason) {
  const e = state.event;
  if (e.active) return;
  e.active = true;
  e.name = currentEventName();
  e.openedAt = Date.now();
  clearTimeout(e.timer);
  e.timer = setTimeout(() => {
    if (!e.active || state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
    if (state.lastPick.kind === 'event' && Date.now() - state.lastPick.at < 3000) return;
    emit('event_timeout', { room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
    schedulePick('event', 'event_fallback', '');
  }, 3000);
  emit('event_open', { reason, room: state.room?.name ?? null, position: posObj(bot?.entity?.position), event: e.name || null });
  state.started = true;
}
function decideRoute() {
  const offers = [...state.fork.offers.values()].sort((a, b) => a.slot - b.slot);
  const byTag = offers.map((o) => ({ ...o, kind: KIND_BY_TAG[o.tag] || 'unknown' }));
  const pref = cfg.routePrefer;
  const findKind = (k) => byTag.find((o) => o.kind === k) || null;
  let pick = null;
  let reason = '';
  if (pref === 'any') {
    // any = easiest first: rest (+8 HP, no fight) → fight → event/shop → elite; last resort slot 1
    for (const k of ['rest', 'fight', 'event', 'shop', 'elite']) {
      const cand = findKind(k);
      if (cand) { pick = cand; reason = `prefer_any_${k}`; break; }
    }
    if (!pick) { pick = byTag.find((o) => o.slot === 1) || byTag[0] || null; reason = 'prefer_any_slot1'; }
  } else {
    pick = findKind(pref);
    if (pick) reason = `prefer_${pref}`;
    else {
      // secondary preference: event <-> shop, then slot 1
      const secondary = pref === 'shop' ? ['event'] : ['shop', 'event'];
      for (const k of secondary) {
        const cand = findKind(k);
        if (cand) { pick = cand; reason = `fallback_${k}`; break; }
      }
      if (!pick) { pick = byTag.find((o) => o.slot === 1) || byTag[0] || null; reason = 'fallback_slot1'; }
    }
  }
  const preferredAvailable = pref === 'any' ? true : !!findKind(pref);
  // legal reroll only when all 3 offers are known and the preferred node is absent
  const canAbandon = pref !== 'any' && offers.length >= 3 && !preferredAvailable && state.forkRestarts < cfg.forkRestarts;
  return {
    slot: pick?.slot ?? 1, tag: pick?.tag ?? null, name: pick?.name ?? null, kind: pick?.kind ?? null,
    reason, prefer: pref, preferred_available: preferredAvailable, can_abandon: canAbandon,
    offers_known: offers.length, fork_restarts: state.forkRestarts, max_fork_restarts: cfg.forkRestarts,
    offers: byTag.map((o) => ({ slot: o.slot, tag: o.tag, kind: o.kind, name: o.name })),
  };
}
function chooseDraft() {
  const offers = [...state.draft.offers.values()].sort((a, b) => a.slot - b.slot);
  if (cfg.draftPolicy === 'smart' && offers.length) {
    let best = null;
    for (const o of offers) {
      const rank = CARD_RANK[o.name];
      if (rank == null) continue;
      if (!best || rank < best.rank) best = { ...o, rank };
    }
    if (best) return { slot: best.slot, card: best.name, rarity: best.rarity, policy: 'smart', reason: 'priority', offers };
  }
  const fallback = offers.find((o) => o.slot === cfg.pick) || offers[0] || null;
  return {
    slot: fallback?.slot ?? cfg.pick, card: fallback?.name ?? null, rarity: fallback?.rarity ?? null,
    policy: 'fallback', reason: offers.length ? 'pick_arg' : 'no_offers', offers,
  };
}
function doPick(kind, source, promptText) {
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting || state.abandoning) return;
  const now = Date.now();
  if (state.lastPick.kind === kind && now - state.lastPick.at < 1200) return;
  let slot = 1;
  let extra = {};
  if (kind === 'draft') {
    const d = chooseDraft();
    slot = d.slot;
    extra = { option: slot, card: d.card, rarity: d.rarity, policy: d.policy, reason: d.reason, offers: d.offers, prompt: promptText.slice(0, 140) };
  } else if (kind === 'event') {
    const hp = state.hud.hp ?? (Number.isFinite(bot?.health) ? Math.round(bot.health) : 20);
    const gold = state.hud.gold ?? 0;
    const evName = currentEventName();
    const d = eventPickFor(evName, hp, gold, cfg.eventPick, state.hud.marks ?? 0);
    slot = d.slot;
    extra = { option: slot, event: evName || null, policy: d.policy, reason: d.reason, hp, gold, marks: state.hud.marks ?? null, prompt: promptText.slice(0, 140) };
  } else {
    const d = decideRoute();
    slot = d.slot;
    extra = { ...d, prompt: promptText.slice(0, 140) };
    if (d.can_abandon && state.room?.name !== 'boss' && state.room?.name !== 'camp') {
      // legal reroll: abandon through the in-game trigger (never RCON), then restart from the entrance
      state.fork.active = false;
      clearTimeout(state.fork.timer);
      state.fork.timer = null;
      state.forkRestarts++;
      state.lastPick = { kind: 'route', slot: 0, at: now };
      state.abandoning = true;
      state.abandonAt = now;
      state.abandonReason = `fork_no_${cfg.routePrefer}`;
      state.restartAt = now + 1500;
      const rec = {
        at_ms: now - state.bornAt, prefer: cfg.routePrefer, reason: state.abandonReason,
        offers: d.offers, restart_no: state.forkRestarts, max_restarts: cfg.forkRestarts,
        room: state.room?.name ?? null, position: posObj(bot?.entity?.position),
        health: bot?.health ?? null, gold: state.hud.gold,
      };
      state.forkAbandons.push(rec);
      emit('fork_abandon', rec);
      sendChat('/trigger ab_abandon set 1', 'fork_abandon');
      return;
    }
  }
  state.lastPick = { kind, slot, at: now };
  const pos = posObj(bot?.entity?.position);
  const room = state.room?.name ?? null;
  if (kind === 'draft') {
    state.pickCount++;
    state.draft.active = false;
    state.draft.offers = new Map();
    state.draftPicks.push({ slot, card: extra.card, rarity: extra.rarity, policy: extra.policy, at_ms: now - state.bornAt });
    emit('pick', { ...extra, slot, kind: 'draft', source, room, position: pos, card: extra.card });
  } else if (kind === 'event') {
    const rec = {
      option: slot, source, prompt: promptText.slice(0, 140), room, position: pos,
      event: state.event.name || null, policy: extra.policy, reason: extra.reason,
      hp: extra.hp, gold: extra.gold, recent_titles: recentTexts(8),
    };
    state.eventPicks.push(rec);
    emit('event_pick', rec);
    state.event.active = false;
    state.event.name = '';
    state.pendingEvent = { name: '', at: 0 };
    clearTimeout(state.event.timer);
    state.event.timer = null;
  } else {
    const rec = { ...extra, source, room, position: pos, recent_titles: recentTexts(8) };
    state.routePicks.push(rec);
    emit('route_pick', rec);
    state.fork.active = false;
    clearTimeout(state.fork.timer);
    state.fork.timer = null;
  }
  sendChat(`/trigger ab_pick${slot} set 1`, kind);
}
function restartRun() {
  if (!state.abandoning) { state.restartAt = 0; return; }
  state.restartAt = 0;
  if (state.goal || state.defeat || state.exiting || state.mode !== 'running') { state.abandoning = false; return; }
  state.abandoning = false;
  state.abandonReason = '';
  state.started = false;
  state.startAt = Date.now();
  state.startRetries = 0;
  state.lastStartRetryAt = 0;
  state.lastPick = { kind: '', slot: 0, at: 0 };
  for (const k of Object.keys(state.pickTimers)) { clearTimeout(state.pickTimers[k]); state.pickTimers[k] = null; }
  clearTimeout(state.fork.timer); state.fork.timer = null; state.fork.active = false; state.fork.offers = new Map();
  clearTimeout(state.event.timer); state.event.timer = null; state.event.active = false; state.event.name = '';
  state.pendingEvent = { name: '', at: 0 };
  state.draft.active = false; state.draft.offers = new Map();
  state.walk.active = false; state.walk.wanted = false;
  state.fighting = false; state.targetId = null;
  state.combat.retreatUntil = 0; state.combat.eatPending = false; state.combat.bossIntroUntil = 0;
  emit('run_restart', {
    reason: 'fork_reroll', run: state.runStarts + 1, fork_restarts: state.forkRestarts,
    room: state.room?.name ?? null, position: posObj(bot?.entity?.position),
    health: bot?.health ?? null, gold: state.hud.gold,
  });
  sendStart('restart');
}

// ---- shop sequence ---------------------------------------------------------------------------
function startShop(reason) {
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
  if (state.shop.seq) return;
  if (state.shop.lastLeaveAt && Date.now() - state.shop.lastLeaveAt < 1500) return;
  runShop(reason);
}
function sendShopLeave(via) {
  const s = state.shop;
  s.leaves++;
  s.lastLeaveAt = Date.now();
  state.shopLeaves.push({ at_ms: Date.now() - state.bornAt, via, gold: state.hud.gold, room: state.room?.name ?? null });
  emit('shop_leave', {
    via, gold: state.hud.gold, bought: s.buys.filter((b) => b.bought === true).length,
    attempts: s.buys.length, room: state.room?.name ?? null, position: posObj(bot?.entity?.position),
  });
  sendChat('/trigger ab_leave set 1', via || 'shop');
}
function resolveShopBuy(inf, bought, reason, message) {
  const s = state.shop;
  if (!inf || inf.resolved) return false;
  inf.resolved = true;
  if (s.inflight === inf) s.inflight = null;
  emit('shop_buy', {
    slot: inf.slot, item: inf.item, cost: inf.cost, sent: true, bought, reason,
    gold_before: inf.goldBefore, gold_after: state.hud.gold,
    message: message ?? null, position: posObj(bot?.entity?.position),
  });
  s.buys.push({ slot: inf.slot, item: inf.item, bought, sent: true, reason });
  return true;
}
function noteShopMessage(text) {
  const s = state.shop;
  if (!s.seq && !s.active) return;
  if (text.includes('你带着货物离开了流浪商人')) {
    emit('shop_left_confirm', { gold: state.hud.gold, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
    return;
  }
  const inf = s.inflight && !s.inflight.resolved ? s.inflight : null;
  const m = text.match(/金币不足[，,]?\s*(\S+?)\s*需要\s*(\d+)\s*金/);
  if (m) {
    s.insufficientMsgs++;
    if (inf) resolveShopBuy(inf, false, 'insufficient_gold', text);
    else emit('shop_insufficient', { message: text, gold: state.hud.gold, room: state.room?.name ?? null });
    return;
  }
  if (/(已经售出了|已售出)/.test(text)) {
    // The refreshed listing after a SUCCESSFUL buy also says "已售出" — do not finalize here;
    // the grant line / gold delta / timeout decides. Remember it for the timeout fallback only.
    if (inf) inf.soldOut = true;
    return;
  }
  if (inf) {
    if (/获得遗物/.test(text)) { resolveShopBuy(inf, true, 'relic_granted', text); return; }
    if (/(获得秘卷|获得残页|获得卡牌|获得新秘卷)/.test(text)) { resolveShopBuy(inf, true, 'card_granted', text); return; }
    if (/(已拥有该遗物|遗物.*已满|遗物栏已满)/.test(text)) { resolveShopBuy(inf, false, 'relics_full', text); return; }
    if (/(生命已满|无需治疗)/.test(text)) { resolveShopBuy(inf, false, 'full_hp', text); return; }
    if (inf.slot === 3 && /(回复\s*\d+\s*点生命|花费\s*\d+\s*金币)/.test(text)) { resolveShopBuy(inf, true, 'healed', text); return; }
    if (inf.slot === 2 && /花费\s*\d+\s*金币|获得新秘卷|已加入牌组/.test(text)) { resolveShopBuy(inf, true, 'card_bought', text); return; }
  }
}
function chooseShopItem(gold, hp, boughtSlots) {
  // smart purchase: heal when hurt, then relic (18g), then card (12g), then heal as a last resort
  const can = (slot) => !boughtSlots.has(slot) && (gold == null || gold >= SHOP_ITEMS[slot].cost);
  const hurt = hp != null && hp <= 15;
  if (hurt && can(3)) return 3;
  if (can(1)) return 1;
  if (can(2)) return 2;
  if (hp != null && hp < 20 && can(3)) return 3;
  return 0;
}
async function runShop(reason) {
  const s = state.shop;
  if (s.seq || state.exiting) return;
  s.seq = true;
  s.active = true;
  s.forceLeave = false;
  s.enteredAt = Date.now();
  s.enterCount++;
  s.boughtSlots = new Set();
  const arriveRoom = roomAt(bot?.entity?.position)?.name ?? null;
  emit('shop_enter', {
    reason, room: arriveRoom, gold: state.hud.gold, hp: state.hud.hp ?? (Number.isFinite(bot?.health) ? Math.round(bot.health) : null),
    shop_buy: cfg.shopBuy, policy: s.policy, position: posObj(bot?.entity?.position),
  });
  try {
    await sleep(1500);
    captureHud();
    const maxItems = cfg.shopBuy <= 0 ? 0 : Math.min(3, cfg.shopBuy);
    if (maxItems === 0) {
      emit('shop_buy', { slot: 0, item: null, cost: 0, sent: false, bought: false, reason: 'shop_buy_0', gold_before: state.hud.gold, gold_after: state.hud.gold, policy: s.policy, position: posObj(bot?.entity?.position) });
    }
    for (let n = 0; n < maxItems; n++) {
      if (state.goal || state.defeat || state.exiting || s.forceLeave) break;
      captureHud();
      await sleep(80);
      const goldBefore = state.hud.gold;
      const relicBefore = state.hud.relics;
      const hpBefore = state.hud.hp;
      const hpNow = hpBefore ?? (Number.isFinite(bot?.health) ? Math.round(bot.health) : null);
      const slot = chooseShopItem(goldBefore, hpNow, s.boughtSlots);
      if (!slot) break;
      const item = SHOP_ITEMS[slot];
      s.boughtSlots.add(slot);
      if (goldBefore != null && goldBefore < item.cost) {
        emit('shop_buy', {
          slot, item: item.name, cost: item.cost, sent: false, bought: false, reason: 'insufficient_gold',
          gold_before: goldBefore, gold_after: goldBefore, hud_relics_before: relicBefore, hud_relics_after: relicBefore,
          policy: s.policy, note: 'HUD gold below cost; trigger not sent', position: posObj(bot?.entity?.position),
        });
        s.buys.push({ slot, item: item.name, cost: item.cost, bought: false, sent: false, reason: 'insufficient_gold', goldBefore, goldAfter: goldBefore });
        continue;
      }
      s.inflight = { slot, item: item.name, cost: item.cost, goldBefore, relicsBefore: relicBefore, hpBefore, at: Date.now(), resolved: false };
      sendChat(`/trigger ${item.trigger} set 1`, 'shop');
      await sleep(1500);
      if (s.inflight && !s.inflight.resolved && s.inflight.slot === slot && s.inflight.at === state.shop.inflight?.at) {
        const inf = s.inflight;
        inf.resolved = true;
        s.inflight = null;
        captureHud();
        const goldAfter = state.hud.gold;
        const relicsAfter = state.hud.relics;
        const hpAfter = state.hud.hp;
        const goldSpent = goldBefore != null && goldAfter != null ? goldBefore - goldAfter : null;
        const relicGained = relicBefore != null && relicsAfter != null ? relicsAfter - relicBefore : null;
        const hpGained = hpBefore != null && hpAfter != null ? hpAfter - hpBefore : null;
        let bought = null;
        let why = 'unconfirmed';
        if (slot === 1 && relicGained != null && relicGained >= 1) { bought = true; why = 'relic_gained'; }
        else if (goldSpent != null && goldSpent >= item.cost) { bought = true; why = 'gold_spent'; }
        else if (slot === 3 && hpGained != null && hpGained >= 1) { bought = true; why = 'hp_gained'; }
        else if (inf.soldOut) { bought = false; why = 'sold_out'; }
        else if (goldSpent === 0) { bought = false; why = 'no_gold_change'; }
        emit('shop_buy', {
          slot, item: item.name, cost: item.cost, sent: true, bought, reason: why,
          gold_before: goldBefore, gold_after: goldAfter,
          hud_relics_before: relicBefore, hud_relics_after: relicsAfter,
          hud_hp_before: hpBefore, hud_hp_after: hpAfter, policy: s.policy,
          note: 'inferred from HUD after server message timeout', position: posObj(bot?.entity?.position),
        });
        s.buys.push({ slot, item: item.name, cost: item.cost, bought, sent: true, reason: why, goldBefore, goldAfter });
      }
    }
    await sleep(s.forceLeave ? 300 : 1200);
    if (!state.goal && !state.defeat && !state.exiting) sendShopLeave(s.forceLeave ? 'assist' : 'shop');
  } catch (e) {
    emit('shop_error', { error: String(e?.message || e), stack: String(e?.stack || '').slice(0, 400) });
  } finally {
    s.seq = false;
    s.active = false;
    s.inflight = null;
  }
}

// ---- walk mode ------------------------------------------------------------------------------
function emitWalkDoor(reason, room, ng, p, extra = {}) {
  emit('walk_door', {
    reason, room: room?.name ?? null, room_id: room?.id ?? null,
    gate: ng?.gate?.name ?? null, gate_dir: ng?.gate?.dir ?? null,
    gate_x: ng?.gate?.x ?? null, gate_z: ng?.gate?.z ?? null,
    distance: round2(ng?.dist ?? -1), position: posObj(p), ...extra,
  });
}
function enterWalk(reason, room) {
  const w = state.walk;
  if (!room || !bot?.entity) { w.wanted = true; w.wantedReason = reason; return; }
  const p = bot.entity.position;
  const ng = nearestGate(room, p);
  w.active = true;
  w.wanted = false;
  w.roomId = room.id;
  w.gate = ng.gate;
  w.gateDist = ng.dist;
  w.phase = 'gate';
  w.startedAt = Date.now();
  w.lastProgressAt = Date.now();
  w.lastPos = null;
  w.retries = 0;
  w.stuck = 0;
  w.stuckTotal = 0;
  w.gateReachedAt = 0;
  w.noRoomAt = 0;
  w.lastLookAt = 0;
  w.enterReason = reason;
  state.walkStarts++;
  emit('walk_start', {
    room: room.name, room_id: room.id,
    gate: ng.gate?.name ?? null, gate_dir: ng.gate?.dir ?? null,
    gate_x: ng.gate?.x ?? null, gate_z: ng.gate?.z ?? null,
    distance: round2(ng.dist), position: posObj(p), reason,
  });
  emitWalkDoor('start', room, ng, p);
  try {
    bot.lookAt(bot.entity.position.offset(ng.gate.x - p.x, (ROOM_Y + 1.6) - p.y, ng.gate.z - p.z), true);
    w.lastLookAt = Date.now();
  } catch { /* ignore */ }
  ctrl('forward', true);
  ctrl('sprint', ng.dist > 2.2);
}
function endWalk(reason, extra = {}) {
  const w = state.walk;
  const was = w.active;
  w.active = false;
  w.wanted = false;
  w.gate = null;
  w.phase = 'gate';
  w.lastPos = null;
  w.gateReachedAt = 0;
  w.noRoomAt = 0;
  clearControls();
  if (was) emit('walk_end', { reason, room: state.room?.name ?? null, ...extra });
}
function wantWalk(reason, rawText) {
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
  if (!bot?.entity) return;
  const p = bot.entity.position;
  const room = roomAt(p);
  const w = state.walk;
  if (room && room.name === 'boss') { w.wanted = false; return; }
  if (countHostiles(14) > 0) {
    w.wanted = true;
    w.wantedReason = reason;
    const now = Date.now();
    if (now - w.deferredEmittedAt > 1200) {
      w.deferredEmittedAt = now;
      emit('walk_deferred', { reason, room: room?.name ?? null, hostiles: countHostiles(14), position: posObj(p) });
    }
    return;
  }
  if (w.active) {
    if (room && w.roomId === room.id && reason !== 'assist') return; // gate hint repeated; keep walking
    const ng = nearestGate(room, p);
    w.roomId = room?.id ?? null;
    w.gate = ng.gate;
    w.gateDist = ng.dist;
    w.phase = 'gate';
    w.retries = 0;
    w.stuck = 0;
    w.stuckTotal = 0;
    w.gateReachedAt = 0;
    w.lastProgressAt = Date.now();
    w.lastPos = null;
    if (room) emitWalkDoor('retarget', room, ng, p, { reason });
    return;
  }
  w.wanted = false;
  enterWalk(reason, room);
}
function walkStuck(room, p, gate, gateDist, why) {
  const w = state.walk;
  const now = Date.now();
  w.retries++;
  w.stuck++;
  w.stuckTotal++;
  w.lastStuckEmitAt = now;
  w.lastProgressAt = now;
  w.lastPos = null;
  w.gateReachedAt = 0;
  const toCenter = w.phase === 'gate' && w.stuckTotal >= 2 && gateDist > 4;
  const switchGate = w.phase === 'gate' && !toCenter && w.stuckTotal >= 5 && room.gateList.length > 1;
  emit('walk_stuck', {
    reason: why, room: room?.name ?? null, gate: gate?.name ?? null, phase: w.phase,
    retries: w.retries, stuck_total: w.stuckTotal, distance: round2(gateDist ?? -1),
    position: posObj(p),
    action: toCenter ? 'via_center' : switchGate ? 'switch_gate' : 'jump+strafe',
  });
  jumpFor(420);
  w.lastStuckEmitAt = now;
  if (toCenter) {
    w.phase = 'center';
    w.retries = 0;
    w.lastProgressAt = now;
    w.lastPos = null;
    emitWalkDoor('via_center', room, { gate, dist: gateDist }, p, { phase: 'center' });
    return;
  }
  if (switchGate) {
    const sorted = [...room.gateList].sort((a, b) => Math.hypot(p.x - a.x, p.z - a.z) - Math.hypot(p.x - b.x, p.z - b.z));
    const cur = sorted.findIndex((g) => g.name === gate.name);
    const next = sorted[(cur + 1) % sorted.length];
    w.gate = next;
    w.phase = 'gate';
    w.retries = 0;
    w.gateReachedAt = 0;
    w.lastProgressAt = now;
    w.lastPos = null;
    emitWalkDoor('switch_gate', room, { gate: next, dist: Math.hypot(p.x - next.x, p.z - next.z) }, p);
    return;
  }
  const dir = w.stuckTotal % 2 === 1 ? 'left' : 'right';
  const other = dir === 'left' ? 'right' : 'left';
  ctrl(other, false);
  ctrl(dir, true);
  setTimeout(() => { ctrl(dir, false); }, 260);
}
function walkStep(room, p) {
  const w = state.walk;
  const now = Date.now();
  if (!room) {
    ctrl('forward', false);
    if (!w.noRoomAt) w.noRoomAt = now;
    if (now - w.noRoomAt > 2500 && now - w.lastStuckEmitAt > 1200) {
      w.lastStuckEmitAt = now;
      w.noRoomAt = now;
      emit('walk_stuck', { reason: 'outside_room', room: null, gate: w.gate?.name ?? null, position: posObj(p), action: 'jump' });
      jumpFor(320);
    }
    return;
  }
  if (room.id !== w.roomId || !w.gate) {
    w.roomId = room.id;
    const ng = nearestGate(room, p);
    w.gate = ng.gate;
    w.phase = 'gate';
    w.retries = 0;
    w.stuck = 0;
    w.gateReachedAt = 0;
    w.lastProgressAt = now;
    w.lastPos = null;
    w.noRoomAt = 0;
    emitWalkDoor('room_refresh', room, ng, p);
  }
  const gate = w.gate;
  if (!gate) return;
  const gateDist = Math.hypot(p.x - gate.x, p.z - gate.z);
  const tx = w.phase === 'center' ? room.cx : gate.x;
  const tz = w.phase === 'center' ? room.cz : gate.z;
  const dist = Math.hypot(p.x - tx, p.z - tz);
  w.gateDist = gateDist;
  if (now - w.lastLookAt > 120) {
    w.lastLookAt = now;
    try { bot.lookAt(bot.entity.position.offset(tx - p.x, (ROOM_Y + 1.6) - p.y, tz - p.z), true); } catch { /* ignore */ }
  }
  if (w.phase === 'center') {
    const cDist = Math.hypot(p.x - room.cx, p.z - room.cz);
    if (cDist <= 1.4) {
      w.phase = 'gate';
      w.retries = 0;
      w.stuck = 0;
      w.lastProgressAt = now;
      w.lastPos = null;
      emitWalkDoor('center_reached', room, { gate, dist: gateDist }, p, { phase: 'gate' });
    }
  }
  // controls
  if (w.phase === 'gate' && gateDist <= 1.4) {
    // inside the server trigger radius (1.8): stop pushing, wait for the teleport
    ctrl('forward', false);
    ctrl('sprint', false);
    if (!w.gateReachedAt) {
      w.gateReachedAt = now;
      w.gatesReached++;
      emit('walk_gate', {
        room: room.name, room_id: room.id, gate: gate.name, gate_dir: gate.dir,
        gate_x: gate.x, gate_z: gate.z, distance: round2(gateDist), position: posObj(p),
      });
    }
  } else {
    ctrl('forward', true);
    ctrl('sprint', dist > 2.2);
  }
  // teleport grace: if we are within 1.8 but the server did not move us, re-approach
  if (w.phase === 'gate' && gateDist <= 1.8) {
    if (!w.gateReachedAt) {
      w.gateReachedAt = now;
      w.gatesReached++;
      emit('walk_gate', {
        room: room.name, room_id: room.id, gate: gate.name, gate_dir: gate.dir,
        gate_x: gate.x, gate_z: gate.z, distance: round2(gateDist), position: posObj(p),
      });
    } else if (now - w.gateReachedAt > 1500) {
      walkStuck(room, p, gate, gateDist, 'gate_reached_no_teleport');
    }
  }
  // progress / stuck detection: 1.2s without moving > 0.45 blocks
  if (!w.lastPos || Math.hypot(p.x - w.lastPos.x, p.z - w.lastPos.z) > 0.45) {
    w.lastPos = { x: p.x, z: p.z };
    w.lastProgressAt = now;
    if (w.retries > 0) w.retries = 0;
  } else if (now - w.lastProgressAt > 1200 && now - w.lastStuckEmitAt > 1000) {
    if (!(w.gateReachedAt && now - w.gateReachedAt < 1500)) {
      walkStuck(room, p, gate, gateDist, w.phase === 'center' ? 'center_stuck' : 'stuck');
    }
  }
}

// ---- HUD / start / goal / defeat -------------------------------------------------------------
function isWalkTrigger(text, source) {
  if (source === 'actionbar') return text.includes('铁栅门');
  return text.includes('前路已开') || text.includes('铁栅门已开启') || text.includes('穿过大厅去找那扇门') || text.includes('走向任意一道铁栅门');
}
function handleAssist(text) {
  state.assistCount++;
  const s = state.shop;
  if (text.includes('商店') || text.includes('离开')) {
    s.forceLeave = true;
    emit('assist', { kind: 'shop_leave', message: text, shop_seq: s.seq, gold: state.hud.gold, room: state.room?.name ?? null });
    if (!s.seq && state.mode === 'running' && state.room?.name === 'shop') sendShopLeave('assist');
    return;
  }
  emit('assist', { kind: 'walk', message: text, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
  if (state.mode === 'running') {
    state.started = true;
    const p = bot?.entity?.position;
    const room = roomAt(p);
    if (room && room.name === 'boss') return;
    state.walk.wanted = true;
    state.walk.wantedReason = 'assist';
    wantWalk('assist', text);
  }
}
function handleServerText(rawText, source) {
  const text = clean(rawText);
  if (!text) return;
  if (state.goal || state.defeat || state.exiting) return;
  // during a legal abandon+restart reroll: the settlement texts ("悬赏结算", "已离开深渊") are not a defeat
  if (state.abandoning) {
    if (text.includes('已离开深渊')) {
      state.restartAt = Math.min(state.restartAt || Infinity, Date.now() + 1200);
      emit('abandon_title', { text, source, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
    }
    return;
  }
  if (text.includes('首领已陨落') || text.includes('第二幕 · 余烬回廊') || text.includes('第二幕·余烬回廊')) { onGoal(text, source); return; }
  if (text.includes('深渊吞没了你') || text.includes('悬赏结算')) { onDefeat(text, source); return; }
  if (text.includes('[驱动]')) { handleAssist(text); return; }
  if (state.mode !== 'running') return;

  // shop side messages (only while a shop sequence is active)
  if (state.shop.seq || state.shop.active) noteShopMessage(text);

  // event name line "【赤泉】" arrives ~0.1-1.5s BEFORE the "奇遇" title and the pick prompt, while
  // the bot is still in the fork room or only just teleported, so the old guard
  // (event.active || room==event) dropped it and every event fell back to option 1. Keep it pending
  // and adopt it in openEvent()/doPick(). Only the 12 event/show lines use a full-line 【...】.
  const evName = parseEventName(text);
  if (evName) {
    state.pendingEvent = { name: evName, at: Date.now() };
    if (state.event.active) state.event.name = evName;
    emit('event_name', { event: evName, room: state.room?.name ?? null, pending: !state.event.active });
  }
  const dOff = parseDraftOffer(text);
  if (dOff) {
    if (!state.draft.active) { state.draft.active = true; state.draft.offers = new Map(); state.draft.openedAt = Date.now(); }
    if (!state.draft.offers.has(dOff.slot)) {
      state.draft.offers.set(dOff.slot, dOff);
      emit('draft_offer', { slot: dOff.slot, name: dOff.name, rarity: dOff.rarity, room: state.room?.name ?? null });
    }
  }

  // prompts: draft / fork / event
  notePrompt(text, source);

  // start confirmation
  if (text.includes('选择一张起始秘卷') || text.includes('选择秘卷') || text.includes('点击 [ 选择 ]')) state.started = true;

  // titles / openers
  if (source === 'title:title' || source === 'title:subtitle') {
    if (text === '悬赏深渊') state.started = true;
    if (text === '前路已开') {
      state.started = true;
      state.draft.active = false;
      state.draft.offers = new Map();
      state.combat.bossIntroUntil = 0;
    }
    if (text === '岔路' || text.includes('三条道路在雾中浮现')) openFork(source);
    if (text === '奇遇' || text.includes('命运的分岔')) openEvent(source);
    if (text === '流浪商人' || text.includes('用金币换取力量')) startShop(source);
  }
  if (text.includes('◆ 岔路') || text.includes('三条岔路')) openFork(source);
  if (text.includes('◆ 奇遇')) openEvent(source);
  if (text.includes('◆ 流浪商人') || text.includes('遗物盲盒') || text.includes('用金币换取力量') || text.includes('离开商店')) startShop(source);

  // fork offer lines
  const off = parseForkOffer(text);
  if (off && state.mode === 'running' && !state.goal && !state.defeat) {
    if (!state.fork.active) openFork('offer:' + source);
    if (state.fork.active && !state.fork.offers.has(off.slot)) {
      state.fork.offers.set(off.slot, off);
      emit('offer', { slot: off.slot, tag: off.tag, kind: KIND_BY_TAG[off.tag] || null, name: off.name, room: state.room?.name ?? null });
    }
  }

  // walk triggers
  if (isWalkTrigger(text, source)) wantWalk(`text:${source}`, text);
}

function onGoal(text, source) {
  if (state.goal || state.defeat || state.exiting) return;
  state.goal = true;
  state.mode = 'goal';
  state.goalAt = Date.now();
  state.goalEvidence = text;
  state.draft.active = false;
  state.draft.offers = new Map();
  state.abandoning = false;
  state.restartAt = 0;
  clearTimeout(state.deathTimer);
  clearTimeout(state.fork.timer);
  clearTimeout(state.event.timer);
  for (const k of Object.keys(state.pickTimers)) { clearTimeout(state.pickTimers[k]); state.pickTimers[k] = null; }
  try { endWalk('goal'); } catch { /* ignore */ }
  clearControls();
  captureHud(true);
  emit('goal_reached', {
    evidence: text, source, title: state.lastTitle, subtitle: state.lastSubtitle,
    room: state.room?.name ?? null, visited: [...state.visited],
    position: posObj(bot?.entity?.position), health: bot?.health ?? null, gold: state.hud.gold,
    kills: state.kills, route_picks: state.routePicks.length, event_picks: state.eventPicks.length,
    shop_buys: state.shop.buys.length, shop_bought: state.shop.buys.filter((b) => b.bought === true).length,
    fork_restarts: state.forkRestarts, run_starts: state.runStarts,
    draft_cards: state.draftPicks.map((p) => p.card).filter(Boolean),
    min_health: round2(state.minHealth),
    combat: { apples_eaten: state.combat.applesEaten, retreats: state.combat.retreats },
    hud_lines: state.hud.lines, sounds_custom: state.sounds.custom,
  });
  const lingerMs = Math.max(1000, cfg.linger * 1000);
  clearTimeout(state.lingerTimer);
  state.lingerTimer = setTimeout(() => finish(0, 'goal'), lingerMs);
}
function onDefeat(text, source) {
  if (state.goal || state.defeat || state.exiting) return;
  state.defeat = true;
  state.mode = 'defeat';
  state.defeatAt = Date.now();
  state.defeatEvidence = text;
  state.draft.active = false;
  state.draft.offers = new Map();
  clearTimeout(state.deathTimer);
  clearTimeout(state.fork.timer);
  clearTimeout(state.event.timer);
  for (const k of Object.keys(state.pickTimers)) { clearTimeout(state.pickTimers[k]); state.pickTimers[k] = null; }
  try { endWalk('defeat'); } catch { /* ignore */ }
  clearControls();
  captureHud(true);
  emit('defeat', {
    evidence: text, source, title: state.lastTitle, subtitle: state.lastSubtitle,
    room: state.room?.name ?? null, visited: [...state.visited],
    position: posObj(bot?.entity?.position), health: bot?.health ?? null, gold: state.hud.gold,
    kills: state.kills, route_picks: state.routePicks, event_picks: state.eventPicks, shop_buys: state.shop.buys,
    fork_restarts: state.forkRestarts, run_starts: state.runStarts,
    draft_cards: state.draftPicks.map((p) => p.card).filter(Boolean),
    min_health: round2(state.minHealth),
    combat: { apples_eaten: state.combat.applesEaten, retreats: state.combat.retreats, combat_jumps: state.combat.combatJumps },
  });
  const lingerMs = Math.max(1000, Math.min(cfg.linger, 3) * 1000);
  clearTimeout(state.lingerTimer);
  state.lingerTimer = setTimeout(() => finish(3, 'defeat'), lingerMs);
}

// ---- combat ----------------------------------------------------------------------------------
function combatTick() {
  if (!bot?.entity) return;
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting || state.dead) return;
  if (state.abandoning) { setMove(false); return; }

  // kill accounting: a tracked target disappeared from entities (never count the death burst)
  if (!state.dead && state.lastTargetId != null && !bot.entities[state.lastTargetId]) {
    state.kills++;
    emit('kill', { kills: state.kills, target_name: state.lastTargetName, room: state.room?.name ?? null, position: posObj(bot.entity.position), health: bot.health });
    state.lastTargetId = null;
    state.lastTargetName = null;
    state.targetId = null;
  }

  const target = pickTarget();
  if (!target) {
    state.targetId = null;
    if (state.fighting) {
      state.fighting = false;
      emit('clear', {
        kills: state.kills, room: state.room?.name ?? null, health: bot.health,
        position: posObj(bot.entity.position), gold: state.hud.gold,
      });
    }
    if (!state.walk.active) setMove(false);
    return;
  }
  if (state.walk.active) return; // walk loop owns movement; walkTick cancels walk when hostiles are near
  if (!Number.isFinite(bot.health)) return;
  if (bot.health < state.minHealth) state.minHealth = bot.health;

  state.targetId = target.id;
  state.lastTargetId = target.id;
  state.lastTargetName = target.name;
  if (!state.fighting) {
    state.fighting = true;
    emit('fight_start', {
      target: target.name, target_id: target.id, room: state.room?.name ?? null,
      enemies: countHostiles(48), health: bot.health, position: posObj(bot.entity.position),
    });
  }
  const p = bot.entity.position;
  const room = roomAt(p);
  const cx = room?.cx ?? p.x;
  const cz = room?.cz ?? p.z;
  const tp = target.position;
  const dist = Math.hypot(tp.x - p.x, tp.z - p.z);
  const now = Date.now();
  const c = state.combat;
  const nm = nearestMeleeDist();

  // --- golden apple timing: eat when it is safe, keep the last apple for the boss, pre-eat before boss ---
  if (cfg.heal && !state.eating && !state.skillBusy && findHotbarSlot('golden_apple') >= 0) {
    const boss = state.room?.name === 'boss';
    const apples = countItem('golden_apple');
    const meleeNear = combatThreats(4.6).filter((h) => MELEE.has(h.e.name)).length;
    // boss intro: top up before the ravager closes in
    if (boss && c.bossIntroUntil && now < c.bossIntroUntil && now >= state.nextHealAt && apples >= 1 && bot.health <= 18 && nm >= 4.2) {
      c.bossIntroUntil = 0;
      eatGolden();
    } else if (boss && now >= state.nextHealAt && bot.health <= 15) {
      // boss: eat as soon as a hit could kill us (ravager hits ~2.3-2.9, husks 5) — keep 1 apple in reserve
      eatGolden();
    } else if (!boss && now >= state.nextHealAt) {
      const roomName = state.room?.name || '';
      const safe = meleeNear <= 2 || bot.health <= 11;
      if (roomName === 'combat_a' || roomName === 'entrance') {
        // stage 1 is light: keep both apples for stage 2 / the boss unless already in real danger
        if ((apples >= 2 && bot.health <= 10) || (apples === 1 && bot.health <= 6)) {
          if (meleeNear <= 1 || bot.health <= 6) eatGolden();
        }
      } else if (apples >= 2 && bot.health <= 16 && safe) {
        // stage 2 / route fights: spend one of two apples, but keep the second one for the boss
        eatGolden();
      } else if (apples <= 1 && bot.health <= 8 && (meleeNear <= 1 || bot.health <= 6)) {
        // the last apple is the boss opener: keep it through route fights unless HP<=8 (and the
        // moment is safe); C3-2 low_hp_speed/alley made route mobs chip harder, and burning the
        // last apple in combat_b left the boss room at 0 apples -> ravager died but husks won.
        eatGolden();
      }
    }
  }

  // --- movement: kite (retreat after each swing / toward room centre near walls), else approach --
  const maxAxis = Math.max(Math.abs(p.x - cx), Math.abs(p.z - cz));
  const wallW = Math.min(2.4, Math.max(0, (maxAxis - 6.8) / 2.2));
  let mode = 'hold';
  if (state.eating) mode = 'retreat';
  else if (now < c.retreatUntil) mode = 'retreat';
  else if (dist > 2.3) mode = 'approach';
  if (mode !== 'hold') {
    const ux = (tp.x - p.x) / (dist || 1);
    const uz = (tp.z - p.z) / (dist || 1);
    let dx;
    let dz;
    if (mode === 'approach') {
      dx = ux; dz = uz;
    } else {
      dx = -ux; dz = -uz;
      if (wallW > 0) {
        const vx = cx - p.x, vz = cz - p.z;
        const vd = Math.hypot(vx, vz) || 1;
        dx += (vx / vd) * wallW * 1.7;
        dz += (vz / vd) * wallW * 1.7;
      }
    }
    // strafe against ranged mobs while not eating
    const rangedNear = combatThreats(13).find((h) => RANGED.has(h.e.name));
    if (rangedNear && !state.eating) {
      if (now >= c.nextStrafeAt) { c.nextStrafeAt = now + 520; c.strafeDir = -c.strafeDir; }
      dx += -uz * c.strafeDir * 0.75;
      dz += ux * c.strafeDir * 0.75;
    }
    const dl = Math.hypot(dx, dz);
    if (dl > 0.05) {
      dx /= dl; dz /= dl;
      ctrl('forward', true);
      ctrl('sprint', true);
      if (now - state.lastAimAt > 110) {
        state.lastAimAt = now;
        try { bot.lookAt(bot.entity.position.offset(dx * 3, (ROOM_Y + 1.5) - p.y, dz * 3), true); } catch { /* ignore */ }
      }
      if (mode === 'retreat') {
        if (!c.lastPos || Math.hypot(p.x - c.lastPos.x, p.z - c.lastPos.z) > 0.3 || now - (c.progressAt || 0) > 1000) {
          if (c.lastPos && Math.hypot(p.x - c.lastPos.x, p.z - c.lastPos.z) <= 0.3 && now - (c.progressAt || 0) > 1000) {
            c.progressAt = now; c.lastPos = { x: p.x, z: p.z };
            c.combatJumps++;
            jumpFor(360);
            emit('combat_jump', { mode, target: target.name, distance: round2(dist), position: posObj(p) });
          } else {
            c.progressAt = now; c.lastPos = { x: p.x, z: p.z };
          }
        }
      } else {
        if (!c.lastPos || Math.hypot(p.x - c.lastPos.x, p.z - c.lastPos.z) > 0.5) {
          c.lastPos = { x: p.x, z: p.z }; c.progressAt = now;
        } else if (now - (c.progressAt || now) > 1200) {
          c.progressAt = now; c.combatJumps++;
          jumpFor(380);
          emit('combat_jump', { mode, target: target.name, distance: round2(dist), position: posObj(p) });
        }
      }
    } else {
      ctrl('forward', false);
      ctrl('sprint', false);
    }
  } else {
    ctrl('forward', false);
    ctrl('sprint', false);
    c.lastPos = { x: p.x, z: p.z };
    c.progressAt = now;
    if (now - state.lastAimAt > 140) {
      state.lastAimAt = now;
      const h = Math.max(0.4, (target.height ?? 1.8) * 0.7);
      try { bot.lookAt(bot.entity.position.offset(tp.x - p.x, (tp.y + h) - p.y, tp.z - p.z), true); } catch { /* ignore */ }
    }
  }

  // melee swing + short back-off (kiting)
  if (dist <= cfg.radius && now >= state.nextSwingAt) {
    state.nextSwingAt = now + cfg.swingMs;
    try { bot.attack(target); state.swings++; } catch { /* ignore */ }
    const near = combatThreats(4.2).filter((h) => MELEE.has(h.e.name)).length;
    const bossRoom = state.room?.name === 'boss';
    // boss room: stay on the ravager instead of long kiting. Kiting stretched kills to 16-23s,
    // letting the enraged ravager + 2 husks chip 16-20 HP; a tight swing cadence (only a short
    // 180ms step-back between swings) bursts the 80 HP boss in ~5-8s before the husks matter.
    let retreatMs;
    if (bossRoom) retreatMs = 180;
    else retreatMs = (near >= 2 || bot.health <= 12) ? 380 : 220;
    c.retreatUntil = now + retreatMs;
    c.retreats++;
  }
  // rod skill (right click): 4-block radius; normal strike hits non-elite/non-boss mobs, while
  // skill/1/special also hits elites and the ravager — so cast whenever any hostile is in range.
  if (cfg.skill && !state.eating && bot.health > 9 && now >= state.nextSkillAt && !state.skillBusy && findHotbarSlot('fishing_rod') >= 0) {
    const nearMobs = hostiles(4.0);
    if (nearMobs.length) castSkill(nearMobs[0].e);
  }
}
async function castSkill(target) {
  if (state.skillBusy || state.eating || state.exiting) return;
  const slot = findHotbarSlot('fishing_rod');
  if (slot < 0) return;
  state.skillBusy = true;
  state.nextSkillAt = Date.now() + 4700; // server cooldown is 100 ticks (5s): one real cast per ~4.7s, no wasted stops
  try {
    await bot.setQuickBarSlot(slot);
    emit('skill_cast', { target: target?.name ?? null, health: bot.health, slot, position: posObj(bot?.entity?.position), room: state.room?.name ?? null });
    bot.activateItem();
    await sleep(170);
    bot.activateItem();
    await sleep(90);
    await bot.setQuickBarSlot(0);
  } catch (e) {
    emit('skill_error', { error: String(e?.message || e) });
  }
  state.skillBusy = false;
}
async function eatGolden() {
  if (state.eating || state.exiting) return;
  const slot = findHotbarSlot('golden_apple');
  if (slot < 0) return;
  state.eating = true;
  state.nextHealAt = Date.now() + 2000;
  state.combat.applesEaten++;
  state.combat.retreatUntil = Math.max(state.combat.retreatUntil, Date.now() + 900);
  try {
    await bot.setQuickBarSlot(slot);
    emit('heal_start', { health: bot.health, slot, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
    await bot.consume();
    emit('heal_done', { health: bot.health, position: posObj(bot?.entity?.position) });
  } catch (e) {
    emit('heal_error', { error: String(e?.message || e), health: bot.health });
  }
  try { await bot.setQuickBarSlot(0); } catch { /* ignore */ }
  state.eating = false;
}

// ---- main 100ms walk / tracking tick ---------------------------------------------------------
function walkTick() {
  if (!bot?.entity || state.exiting) return;
  const p = bot.entity.position;
  const now = Date.now();
  const room = roomAt(p);

  // room tracking from own coordinates (never from server state)
  if (state.mode === 'running' && !state.roomInitialized) initRoom();
  const curId = room?.id ?? null;
  const oldId = state.room?.id ?? null;
  if (state.roomInitialized && curId !== oldId) {
    const old = state.room;
    state.room = room;
    state.roomEnteredAt = now;
    state.combat.roomEnteredAt = now; state.combat.preEaten = false;
    if (room) {
      state.visited.add(room.name);
      if (state.roomTrail[state.roomTrail.length - 1] !== room.name) state.roomTrail.push(room.name);
      if (room.name !== 'camp') state.started = true;
    }
    const wasWalking = state.walk.active;
    emit('teleport', {
      from: old?.name ?? null, to: room?.name ?? null, room_id: room?.id ?? null,
      via: wasWalking ? 'walk' : 'other', was_walking: wasWalking,
      position: posObj(p), visited: [...state.visited],
      walk_gate: wasWalking ? (state.walk.gate?.name ?? null) : null,
    });
    if (room && room.name !== 'camp' && state.mode === 'running') state.started = true;
    if (wasWalking) {
      state.walk.teleports++;
      state.walk.gateReachedAt = 0;
      endWalk('teleport', { to: room?.name ?? null });
    }
    // room changed: any tracked target belonged to the old room; do not count it as a kill
    state.lastTargetId = null;
    state.lastTargetName = null;
    state.targetId = null;
    if (room?.name === 'boss') {
      state.combat.bossIntroUntil = now + 6000;
      emit('boss_intro', { health: bot?.health ?? null, gold: state.hud.gold, position: posObj(p) });
    }
    if (room) state.walk.wanted = false;
  }
  if (room && state.mode === 'running' && room.name !== 'camp' && !state.abandoning) state.started = true;

  // legal abandon+restart reroll (fork hunting): the settlement arrived / grace elapsed -> ab_start
  if (state.abandoning && state.restartAt && now >= state.restartAt) { restartRun(); return; }

  // start retry / failure
  if (state.mode === 'running' && state.startAt && !state.started && !state.abandoning) {
    const dt = now - state.startAt;
    if (dt > 2800 && state.startRetries < 2 && now - state.lastStartRetryAt > 2400) {
      state.startRetries++;
      state.lastStartRetryAt = now;
      emit('start_retry', { retry: state.startRetries, room: room?.name ?? null, position: posObj(p), title: state.lastTitle });
      sendChat('/trigger ab_start set 1', 'retry');
    } else if (dt > 12000) {
      emit('start_failed', { retries: state.startRetries, room: room?.name ?? null, position: posObj(p), title: state.lastTitle, messages: state.messages });
      finish(1, 'start_failed');
      return;
    }
  }

  // HUD poll fallback (scoreboard events may be missed)
  if (now - state.lastHudPoll > 500) { state.lastHudPoll = now; captureHud(); }

  // status heartbeat
  if (state.mode === 'running' && now - state.lastStatusAt > 2000) {
    state.lastStatusAt = now;
    emit('status', {
      room: room?.name ?? null, position: posObj(p), health: bot.health ?? null, food: bot.food ?? null,
      gold: state.hud.gold, target: state.targetId, fighting: state.fighting, walk: state.walk.active,
      kills: state.kills, picks: state.pickCount, routes: state.routePicks.length,
      events: state.eventPicks.length, shop: state.shop.seq, hud_title: state.hud.title,
      run: state.runStarts, fork_restarts: state.forkRestarts, eating: state.eating,
      min_health: round2(state.minHealth),
    });
  }

  // boss room: walking is never needed out of room 9; also cancel a race-started walk
  if (state.walk.active && room?.name === 'boss') {
    emit('walk_cancel', { reason: 'boss_room', room: 'boss', position: posObj(p) });
    endWalk('boss_room');
  }
  // hostiles during a walk -> hand over to combat
  if (state.walk.active && countHostiles(14) > 0) {
    emit('walk_cancel', { reason: 'hostile', room: room?.name ?? null, hostiles: countHostiles(14), position: posObj(p) });
    endWalk('hostile');
    state.walk.wanted = false;
  }
  // deferred / assisted walk start
  if (state.walk.wanted && !state.walk.active && state.mode === 'running' && !state.goal && !state.defeat && !state.abandoning) {
    if (room && room.name === 'boss') {
      state.walk.wanted = false;
    } else if (room && countHostiles(14) === 0) {
      const why = state.walk.wantedReason || 'deferred';
      state.walk.wanted = false;
      enterWalk(why, room);
    } else if (!room && now - state.walk.deferredEmittedAt > 1500) {
      // outside any room: keep waiting; movement will resume once the server places us
    }
  }
  if (state.walk.active) walkStep(room, p);
}

function initRoom() {
  if (state.roomInitialized) return;
  state.roomInitialized = true;
  const r = roomAt(bot?.entity?.position);
  state.room = r;
  if (r) {
    state.visited.add(r.name);
    if (!state.roomTrail.length) state.roomTrail.push(r.name);
  }
}

// ---- summary / shutdown ----------------------------------------------------------------------
function buildSummary(code, reason) {
  try { captureHud(true); } catch { /* ignore */ }
  const w = state.walk;
  const outcome = state.goal ? 'goal' : state.defeat ? 'defeat' : (code === 4 ? 'timeout' : (code === 0 ? 'shutdown' : 'error'));
  const boughtList = state.shop.buys.filter((b) => b.bought === true);
  const insufficientList = state.shop.buys.filter((b) => b.bought !== true && (b.reason === 'insufficient_gold' || b.reason === 'sold_out'));
  return {
    attempt: cfg.attempt, username: cfg.username, route_prefer: cfg.routePrefer,
    pick: cfg.pick, event_pick: cfg.eventPick, shop_buy: cfg.shopBuy,
    outcome, exit_code: code, reason: reason ?? null,
    elapsed_ms: Date.now() - state.bornAt,
    kills: state.kills, swings: state.swings,
    rooms_visited: [...state.visited],
    room_trail: state.roomTrail,
    route_picks: state.routePicks,
    event_picks: state.eventPicks,
    draft_picks: state.pickCount,
    draft_cards: state.draftPicks,
    draft_policy: cfg.draftPolicy,
    fork_restarts: state.forkRestarts,
    fork_abandons: state.forkAbandons,
    run_starts: state.runStarts,
    min_health: round2(state.minHealth),
    combat: {
      apples_eaten: state.combat.applesEaten, retreats: state.combat.retreats,
      combat_jumps: state.combat.combatJumps,
    },
    shop: {
      entered: state.shop.enterCount,
      policy: 'smart',
      buys: state.shop.buys,
      bought_count: boughtList.length,
      bought: boughtList.map((b) => ({ slot: b.slot, item: b.item })),
      insufficient_count: insufficientList.length,
      insufficient_messages: state.shop.insufficientMsgs,
      leaves: state.shop.leaves,
      left: state.shop.leaves > 0,
      gold_history: state.goldHistory,
    },
    gold: state.hud.gold,
    hud: {
      title: state.hud.title, lines: state.hud.lines, gold: state.hud.gold, hp: state.hud.hp,
      marks: state.hud.marks, relics: state.hud.relics, max_relics: state.hud.maxRelics,
      kills: state.hud.kills, act: state.hud.act, stage: state.hud.stage,
    },
    walk: {
      walks_started: state.walkStarts, gates_reached: w.gatesReached, teleports: w.teleports,
      stuck: w.stuck, walk_active: w.active,
    },
    titles: state.titles,
    actionbar_samples: state.actionbarSamples,
    sounds: {
      total: state.sounds.total,
      custom: state.sounds.custom,
      distinct_custom: Object.keys(state.sounds.custom).length,
      vanilla_top: topN(state.sounds.vanilla, 10),
    },
    messages: state.messages, actionbars: state.actionbars,
    assists: state.assistCount,
    goal: state.goal, defeat: state.defeat,
    goal_evidence: state.goalEvidence, defeat_evidence: state.defeatEvidence,
    position: posObj(bot?.entity?.position), health: bot?.health ?? null, food: bot?.food ?? null,
    held_item: heldName(), inventory: inventorySummary(),
    events_total: state.swings,
    start_retries: state.startRetries,
  };
}
function clearAllTimers() {
  for (const k of Object.keys(state.timers)) { clearTimeout(state.timers[k]); state.timers[k] = null; }
  clearTimeout(state.deathTimer); clearTimeout(state.lingerTimer); clearTimeout(state.hudTimer);
  clearTimeout(state.fork.timer); clearTimeout(state.event.timer);
  for (const k of Object.keys(state.pickTimers)) { clearTimeout(state.pickTimers[k]); state.pickTimers[k] = null; }
}
function finish(code, reason) {
  if (state.exiting) return;
  state.exiting = true;
  state.exitCode = code;
  if (!state.goal && !state.defeat) state.mode = 'done';
  try { clearAllTimers(); } catch { /* ignore */ }
  try { endWalk('finish'); } catch { /* ignore */ }
  clearControls();
  let summary = null;
  try { summary = buildSummary(code, reason); } catch (e) { emit('summary_error', { error: String(e?.message || e) }); }
  emit('shutdown', { code, reason: reason ?? null, outcome: summary?.outcome ?? null, elapsed_ms: Date.now() - state.bornAt });
  if (summary) emit('summary', summary);
  try { if (rl) rl.close(); } catch { /* ignore */ }
  try { if (bot) bot.quit(); } catch { /* ignore */ }
  setTimeout(() => { process.exit(code); }, 850);
}
function emitStatus() {
  emit('status', {
    mode: state.mode, room: state.room?.name ?? null, position: posObj(bot?.entity?.position),
    health: bot?.health ?? null, food: bot?.food ?? null, gold: state.hud.gold,
    target: state.targetId, fighting: state.fighting, walk: state.walk.active, ready: state.started,
    kills: state.kills, picks: state.pickCount, routes: state.routePicks.length,
    events: state.eventPicks.length, shop: state.shop.seq,
  });
}

// ---------------------------------------------------------------------------------------------
// Bot wiring
// ---------------------------------------------------------------------------------------------
try {
  if (cfg.log) { try { fs.rmSync(cfg.log, { force: true }); } catch { /* ignore */ } try { fs.mkdirSync(path.dirname(path.resolve(cfg.log)), { recursive: true }); } catch { /* ignore */ } }
  emit('boot', {
    script: 'm1_playthrough.mjs', node: process.version, username: cfg.username, host: cfg.host, port: cfg.port,
    version: cfg.version, auto_start: cfg.autoStart, pick: cfg.pick, event_pick: cfg.eventPick,
    route_prefer: cfg.routePrefer, shop_buy: cfg.shopBuy, timeout_ms: cfg.timeoutMs, attempt: cfg.attempt,
    rooms: ROOMS.map((r) => r.name),
  });
} catch { /* ignore */ }

try {
  bot = mineflayer.createBot({
    host: cfg.host,
    port: cfg.port,
    username: cfg.username,
    version: cfg.version,
    auth: 'offline',
    hideErrors: false,
  });
} catch (e) {
  emit('fatal', { error: String(e?.message || e), stage: 'createBot' });
  process.exit(1);
}

// raw packet tap: sounds (protocol-layer evidence) + actionbar fallback
try {
  bot._client.on('packet', (data, meta) => {
    if (!meta || !meta.name) return;
    if (SOUND_PACKETS.has(meta.name)) { noteSound(meta.name, data); return; }
    if (RAW_SB_PACKETS.has(meta.name)) { noteRawSidebar(meta.name, data); return; }
    if (ACTIONBAR_PACKETS.has(meta.name)) {
      let raw = data?.text ?? data?.message ?? data?.content ?? '';
      if (raw && typeof raw === 'object') raw = JSON.stringify(raw);
      emitActionbar(raw, 'raw:' + meta.name);
    }
  });
} catch (e) { emit('raw_tap_error', { error: String(e?.message || e) }); }

// scoreboard / HUD events
for (const ev of ['scoreboardCreated', 'scoreboardDeleted', 'scoreboardTitleChanged', 'scoreboardPosition', 'scoreUpdated', 'scoreRemoved']) {
  try { bot.on(ev, () => scheduleHudCapture()); } catch { /* ignore */ }
}

function emitActionbar(raw, source) {
  const text = clean(raw);
  if (!text) return;
  const now = Date.now();
  if (state.lastActionbar && state.lastActionbar.text === text && now - state.lastActionbar.at < 250) return;
  state.lastActionbar = { text, at: now };
  state.actionbars++;
  const atMs = now - state.bornAt;
  if (atMs <= 60000 && state.actionbarSamples.length < 14 && !state.actionbarSamples.some((s) => s.text === text)) {
    state.actionbarSamples.push({ at_ms: atMs, text, source });
  }
  emit('actionbar', { text, source, at_ms: atMs });
  try { handleServerText(text, 'actionbar'); } catch (e) { emit('handler_error', { where: 'actionbar', error: String(e?.message || e) }); }
}

// ---- mineflayer events -----------------------------------------------------------------------
bot.on('login', () => {
  emit('login', { username: cfg.username, version: cfg.version });
});
bot.on('spawn', () => {
  if (!bot?.entity) return;
  const p = bot.entity.position;
  if (!state.spawnedOnce) {
    state.spawnedOnce = true;
    emit('spawn', { position: posObj(p), health: bot.health ?? null, food: bot.food ?? null, room: roomAt(p)?.name ?? null });
    clearTimeout(state.timers.connect);
    setTimeout(() => { try { onReady(); } catch (e) { emit('handler_error', { where: 'onReady', error: String(e?.message || e) }); finish(1, 'ready_error'); } }, 900);
  } else {
    state.dead = false;
    emit('respawn', { position: posObj(p), health: bot.health ?? null, room: roomAt(p)?.name ?? null });
    if (!state.roomInitialized) initRoom();
  }
});
function onReady() {
  if (state.exiting || state.mode !== 'connecting') return;
  initRoom();
  state.mode = 'running';
  state.bornAt = state.bornAt || Date.now();
  captureHud(true);
  emit('ready', {
    username: cfg.username, version: cfg.version, host: cfg.host, port: cfg.port,
    room: state.room?.name ?? null, position: posObj(bot.entity.position),
    health: bot.health ?? null, food: bot.food ?? null, inventory: inventorySummary(),
    auto_start: cfg.autoStart, pick: cfg.pick, event_pick: cfg.eventPick,
    route_prefer: cfg.routePrefer, shop_buy: cfg.shopBuy, attempt: cfg.attempt,
    timeout_ms: cfg.timeoutMs,
  });
  if (cfg.autoStart || state.pendingStart) {
    state.startAt = Date.now();
    sendStart(cfg.autoStart ? 'auto-start' : 'stdin');
  }
}
function sendStart(via) {
  if (state.started || state.exiting) return;
  if (!state.startAt) state.startAt = Date.now();
  state.runStarts++;
  emit('start_sent', { via, attempt: cfg.attempt, run: state.runStarts, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
  sendChat('/trigger ab_start set 1', via);
}
bot.on('title', (rawText, kind) => {
  const text = clean(rawText);
  if (!text) return;
  if (kind === 'actionbar') { emitActionbar(text, 'title:actionbar'); return; }
  const k = kind || 'title';
  const atMs = Date.now() - state.bornAt;
  if (k === 'title') state.lastTitle = text;
  else if (k === 'subtitle') state.lastSubtitle = text;
  state.titles.push({ kind: k, text, at_ms: atMs });
  if (state.titles.length > 80) state.titles.shift();
  emit('title', { text, kind: k, at_ms: atMs });
  try { handleServerText(text, 'title:' + k); } catch (e) { emit('handler_error', { where: 'title', error: String(e?.message || e) }); }
});
bot.on('actionBar', (rawText) => {
  emitActionbar(rawText, 'actionBar');
});
bot.on('message', (jsonMsg, position) => {
  let text = '';
  try { text = clean(jsonMsg?.toString?.() ?? String(jsonMsg ?? '')); } catch { /* ignore */ }
  if (!text) return;
  state.messages++;
  emit('message', { text, position: position ?? null });
  try { handleServerText(text, 'message:' + (position ?? 'unknown')); } catch (e) { emit('handler_error', { where: 'message', error: String(e?.message || e) }); }
});
bot.on('chat', (username, message) => {
  const text = clean(message);
  if (!text) return;
  emit('chat', { username, message: text });
  if (username === cfg.username) return;
  if (text.includes('[驱动]')) { try { handleAssist(text); } catch { /* ignore */ } }
});
bot.on('death', () => {
  state.dead = true;
  state.fighting = false;
  state.targetId = null;
  clearControls();
  try { endWalk('death'); } catch { /* ignore */ }
  emit('death', { position: posObj(bot?.entity?.position), room: state.room?.name ?? null, health: 0, kills: state.kills });
  if (!state.goal && !state.defeat && !state.exiting) {
    clearTimeout(state.deathTimer);
    state.deathTimer = setTimeout(() => {
      if (state.goal || state.defeat || state.exiting) return;
      onDefeat('死亡兜底：未收到失败标题', 'death_fallback');
    }, 4500);
  }
});
bot.on('respawn', () => {
  state.dead = false;
  emit('respawn', { position: posObj(bot?.entity?.position), room: state.room?.name ?? null, health: bot?.health ?? null });
});
bot.on('end', (reason) => {
  emit('end', { reason: String(reason ?? ''), mode: state.mode, goal: state.goal, defeat: state.defeat });
  if (state.exiting) return;
  if (state.goal) { state.goal = true; finish(0, 'end_after_goal'); return; }
  if (state.defeat) { finish(3, 'end_after_defeat'); return; }
  finish(1, 'disconnected');
});
bot.on('kicked', (reason) => {
  let r = '';
  try { r = typeof reason === 'string' ? reason : JSON.stringify(reason); } catch { r = String(reason); }
  emit('kicked', { reason: clean(r).slice(0, 300) });
  if (!state.exiting) finish(1, 'kicked');
});
bot.on('error', (err) => {
  const msg = String(err?.message || err);
  emit('error', { error: msg });
  if (!state.spawnedOnce && !state.exiting) {
    setTimeout(() => { if (!state.spawnedOnce && !state.exiting) finish(1, 'connect_error'); }, 800);
  }
});

// ---------------------------------------------------------------------------------------------
// Timers, stdin, process signals
// ---------------------------------------------------------------------------------------------
state.timers.connect = setTimeout(() => {
  if (state.mode === 'connecting' && !state.exiting) {
    emit('connect_timeout', { ms: 20000, room: state.room?.name ?? null });
    finish(1, 'connect_timeout');
  }
}, 20000);
state.timers.main = setInterval(() => { try { combatTick(); } catch (e) { emit('handler_error', { where: 'combatTick', error: String(e?.message || e) }); } }, 50);
state.timers.walk = setInterval(() => { try { walkTick(); } catch (e) { emit('handler_error', { where: 'walkTick', error: String(e?.message || e) }); } }, 100);
state.timers.timeout = setTimeout(() => {
  if (state.exiting) return;
  emit('timeout', {
    timeout_ms: cfg.timeoutMs, elapsed_ms: Date.now() - state.bornAt,
    room: state.room?.name ?? null, position: posObj(bot?.entity?.position),
    health: bot?.health ?? null, walk: state.walk.active, room_trail: state.roomTrail,
    visited: [...state.visited], kills: state.kills,
  });
  finish(4, 'timeout');
}, cfg.timeoutMs);

try {
  rl = readline.createInterface({ input: process.stdin, terminal: false });
  rl.on('line', (line) => {
    const cmd = line.trim();
    if (!cmd) return;
    const [head, ...rest] = cmd.split(/\s+/);
    const arg = rest.join(' ');
    try {
      if (head === 'start') {
        if (state.mode === 'connecting') state.pendingStart = true;
        else sendStart('stdin');
      } else if (head === 'pick') {
        const n = Number(arg);
        if ([1, 2, 3].includes(n)) { cfg.pick = n; emit('stdin', { cmd: 'pick', value: n }); schedulePick('draft', 'stdin_pick', ''); }
      } else if (head === 'leave') {
        if (state.shop.seq) state.shop.forceLeave = true;
        else if (state.mode === 'running') sendShopLeave('stdin');
      } else if (head === 'status') {
        emitStatus();
      } else if (head === 'quit' || head === 'stop') {
        finish(0, 'stdin_quit');
      } else if (head === 'chat') {
        sendChat(arg, 'stdin');
      } else if (head === 'help') {
        process.stdout.write(HELP + '\n');
      } else {
        emit('stdin', { cmd: 'unknown', value: cmd.slice(0, 80) });
      }
    } catch (e) { emit('stdin_error', { cmd: head, error: String(e?.message || e) }); }
  });
  rl.on('close', () => { /* keep running until goal/defeat/timeout/quit */ });
} catch (e) { emit('stdin_error', { error: String(e?.message || e) }); }

process.on('SIGINT', () => { if (!state.exiting) finish(state.goal ? 0 : state.defeat ? 3 : 130, 'sigint'); });
process.on('SIGTERM', () => { if (!state.exiting) finish(state.goal ? 0 : state.defeat ? 3 : 143, 'sigterm'); });
process.on('uncaughtException', (e) => {
  try { emit('fatal', { error: String(e?.stack || e), stage: 'uncaughtException' }); } catch { /* ignore */ }
  if (!state.exiting) finish(1, 'uncaught_exception');
});
process.on('unhandledRejection', (e) => {
  try { emit('unhandled_rejection', { error: String(e?.stack || e) }); } catch { /* ignore */ }
});
