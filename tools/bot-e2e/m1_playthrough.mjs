#!/usr/bin/env node
/**
 * m1_playthrough.mjs — M1-5: Mineflayer bot auto-plays the V4 slice, Act 1 (offline 1.20.1).
 *
 * A deliberately "player-like" client: it only uses what a human can use — chat commands
 * (/trigger ab_start, ab_pick1/2/3, ab_shop1/2/3, ab_leave), WASD/sprint/jump, attacks and
 * right-click rod skill. It does NOT read server state and does NOT teleport. Movement between
 * rooms goes through the iron-gate markers (the server teleports the player when a gate is
 * touched: room/gate_tick.mcfunction, distance=..1.8).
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
  ['血战岔路', 'fight'],
  ['精英伏击', 'elite'],
  ['余烬营地', 'rest'],
];
const KIND_BY_TAG = { 战斗: 'fight', 精英: 'elite', 休整: 'rest', 事件: 'event', 商店: 'shop' };

const SOUND_PACKETS = new Set(['sound_effect', 'entity_sound_effect', 'named_sound_effect']);
const ACTIONBAR_PACKETS = new Set(['action_bar', 'set_action_bar_text']);

const HELP = `
m1_playthrough.mjs — M1-5 V4 Act-1 auto-playthrough bot (Mineflayer 4.x, offline 1.20.1)

Options:
  --host <ip>            server host (default 127.0.0.1)
  --port <port>          server port (default 25567)
  --username <name>      bot username, <=16 chars (default AbyssM1Bot)
  --version <ver>        protocol version (default 1.20.1)
  --auto-start           send /trigger ab_start set 1 after spawn (default off: wait for stdin "start")
  --pick <1|2|3>         draft choice (default 1)
  --event-pick <1|2|3>   event choice (default 1)
  --route-prefer <event|shop|any>  fork preference (default event: event > shop > slot 1)
  --shop-buy <0..3>      max shop items to buy: 1=遗物盲盒 only (default 1), 2=+秘卷残页, 3=+疗伤药膏, 0=none
  --timeout <ms>         hard runtime limit in ms (default 240000; values <1000 are treated as seconds, m0 compat)
  --max-runtime-ms <ms>  alias for --timeout in ms
  --attempt <n>          attempt number stamped on every JSONL event/summary (default 1)
  --linger <sec>         stay online after goal/defeat for driver cleanup (default 6)
  --log <path>           append JSONL events to this file (stdout always mirrors JSONL)
  --swing-ms <ms>        attack interval (default 600)
  --radius <blocks>      attack reach (default 2.9)
  --stop-dist <blocks>   stop approaching target at this distance (default 1.7)
  --aggro <blocks>       target search radius (default 28)
  --heal-at <hp>         eat golden apple at or below this health (default 10)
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

Route/event/shop:
  - fork ("岔路"): parse offer lines "[ 1 ] 【事件】命运岔口 [ 选择 ]" and pick by --route-prefer.
  - event ("奇遇"): pick --event-pick when the "[ 选择 ]" prompt arrives.
  - shop ("流浪商人"): wait 1.5s -> /trigger ab_shop1 set 1 -> wait 1.5s -> (ab_shop2/3 only if
    --shop-buy allows and HUD gold is enough) -> wait -> /trigger ab_leave set 1. Insufficient gold
    is recorded, never retried.
  - drafts: pick --pick.
  - driver assist hints via tellraw "[驱动] ..." (gate / leave shop) are honored; the driver logs them.

Events (JSONL, one object per line, every record has t/attempt/type):
  ready login spawn message title actionbar walk_start walk_door walk_gate walk_stuck walk_cancel
  walk_deferred teleport fight_start kill clear pick route_pick event_pick fork_open event_open
  shop_enter shop_buy shop_insufficient shop_leave shop_left_confirm goal_reached defeat timeout
  shutdown summary (plus status/sound/hud/assist/start_* diagnostics).
`;

// ---------------------------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------------------------
function parseArgs(argv) {
  const cfg = {
    host: '127.0.0.1', port: 25567, username: 'AbyssM1Bot', version: '1.20.1',
    timeoutMs: 240000, log: null, attempt: 1, autoStart: false, pick: 1, eventPick: 1,
    routePrefer: 'event', shopBuy: 1, linger: 6, swingMs: 600, radius: 2.9, stopDist: 1.7,
    aggro: 28, healAt: 10, skill: true, heal: true, dumpRooms: false, help: false,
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
        if (!['event', 'shop', 'any'].includes(v)) throw new Error(`${a} must be event|shop|any (got ${v})`);
        cfg.routePrefer = v; i++; break;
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
  goalAt: 0, defeatAt: 0, goalEvidence: null, defeatEvidence: null,
  spawnedOnce: false, roomInitialized: false, room: null,
  visited: new Set(), roomTrail: [],
  kills: 0, targetId: null, lastTargetId: null, lastTargetName: null, fighting: false,
  swings: 0, lastAimAt: 0, nextSwingAt: 0, nextSkillAt: 0, nextHealAt: 0,
  eating: false, skillBusy: false, lastHealAt: 0,
  lastTitle: '', lastSubtitle: '', titles: [], messages: 0, actionbars: 0, lastActionbar: null,
  actionbarSamples: [],
  fork: { active: false, offers: new Map(), openedAt: 0, timer: null },
  event: { active: false, openedAt: 0, timer: null },
  shop: {
    seq: false, active: false, enteredAt: 0, lastLeaveAt: 0, forceLeave: false,
    inflight: null, buys: [], leaves: 0, insufficientMsgs: 0, enterCount: 0,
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
function pickTarget() {
  const hs = hostiles(Math.max(64, cfg.aggro));
  return hs.length ? hs[0].e : null;
}
function inventorySummary() {
  try {
    return bot.inventory.items().map((i) => ({ name: i.name, count: i.count, slot: i.slot }));
  } catch { return []; }
}
/** Returns a hotbar index 0..8 for the first matching item, or -1. */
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

function scheduleHudCapture() {
  if (state.hudTimer || state.exiting) return;
  state.hudTimer = setTimeout(() => { state.hudTimer = null; captureHud(); }, 70);
}
function captureHud(force = false) {
  const sb = bot?.scoreboard?.sidebar;
  if (!sb) return;
  let title = '';
  let lines = [];
  try { title = clean(sb.title?.toString?.() ?? sb.title ?? ''); } catch { /* ignore */ }
  try {
    const items = Array.isArray(sb.items) ? sb.items : (sb.items ? Object.values(sb.items) : []);
    const sorted = [...items].sort((a, b) => (b?.value ?? 0) - (a?.value ?? 0));
    lines = sorted.map((it) => clean(it?.displayName?.toString?.() ?? it?.name ?? '')).filter(Boolean);
  } catch { /* ignore */ }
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
  e.openedAt = Date.now();
  clearTimeout(e.timer);
  e.timer = setTimeout(() => {
    if (!e.active || state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
    if (state.lastPick.kind === 'event' && Date.now() - state.lastPick.at < 3000) return;
    emit('event_timeout', { room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
    schedulePick('event', 'event_fallback', '');
  }, 3000);
  emit('event_open', { reason, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
  state.started = true;
}
function decideRoute() {
  const offers = [...state.fork.offers.values()].sort((a, b) => a.slot - b.slot);
  const byTag = offers.map((o) => ({ ...o, kind: KIND_BY_TAG[o.tag] || 'unknown' }));
  const pref = cfg.routePrefer;
  let pick = null;
  let reason = 'fallback_slot1';
  if (pref === 'event' || pref === 'shop') {
    pick = byTag.find((o) => o.kind === pref) || null;
    if (pick) reason = `prefer_${pref}`;
    else {
      const other = pref === 'event' ? 'shop' : 'event';
      pick = byTag.find((o) => o.kind === other) || null;
      if (pick) reason = `fallback_${other}`;
    }
  }
  if (!pick) {
    pick = byTag.find((o) => o.slot === 1) || byTag[0] || null;
    reason = pref === 'any' ? 'prefer_any_slot1' : 'fallback_slot1';
  }
  return {
    slot: pick?.slot ?? 1, tag: pick?.tag ?? null, name: pick?.name ?? null, kind: pick?.kind ?? null,
    reason, prefer: pref,
    offers: byTag.map((o) => ({ slot: o.slot, tag: o.tag, kind: o.kind, name: o.name })),
  };
}
function doPick(kind, source, promptText) {
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting) return;
  const now = Date.now();
  if (state.lastPick.kind === kind && now - state.lastPick.at < 1200) return;
  let slot = 1;
  let extra = {};
  if (kind === 'draft') {
    slot = cfg.pick;
    extra = { option: slot, prompt: promptText.slice(0, 140) };
  } else if (kind === 'event') {
    slot = cfg.eventPick;
    extra = { option: slot, prompt: promptText.slice(0, 140) };
  } else {
    const d = decideRoute();
    slot = d.slot;
    extra = { ...d, prompt: promptText.slice(0, 140) };
  }
  state.lastPick = { kind, slot, at: now };
  const pos = posObj(bot?.entity?.position);
  const room = state.room?.name ?? null;
  if (kind === 'draft') {
    state.pickCount++;
    emit('pick', { option: slot, kind: 'draft', source, prompt: promptText.slice(0, 140), room, position: pos });
  } else if (kind === 'event') {
    const rec = { option: slot, source, prompt: promptText.slice(0, 140), room, position: pos, recent_titles: recentTexts(8) };
    state.eventPicks.push(rec);
    emit('event_pick', rec);
    state.event.active = false;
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
function noteShopMessage(text) {
  const s = state.shop;
  if (!s.seq && !s.active) return;
  let m = text.match(/金币不足[，,]?\s*(\S+?)\s*需要\s*(\d+)\s*金/);
  if (m) {
    s.insufficientMsgs++;
    if (s.inflight && !s.inflight.resolved) {
      const inf = s.inflight;
      inf.resolved = true;
      s.inflight = null;
      emit('shop_buy', {
        slot: inf.slot, item: inf.item, cost: inf.cost, sent: true, bought: false,
        reason: 'insufficient_gold', gold_before: inf.goldBefore, gold_after: state.hud.gold,
        message: text, position: posObj(bot?.entity?.position),
      });
      s.buys.push({ slot: inf.slot, item: inf.item, bought: false, sent: true, reason: 'insufficient_gold' });
    } else {
      emit('shop_insufficient', { message: text, gold: state.hud.gold, room: state.room?.name ?? null });
    }
    return;
  }
  if (/(已经售出了|已售出)/.test(text)) {
    if (s.inflight && !s.inflight.resolved) {
      const inf = s.inflight;
      inf.resolved = true;
      s.inflight = null;
      emit('shop_buy', {
        slot: inf.slot, item: inf.item, cost: inf.cost, sent: true, bought: false, reason: 'sold_out',
        gold_before: inf.goldBefore, gold_after: state.hud.gold, message: text,
      });
      s.buys.push({ slot: inf.slot, item: inf.item, bought: false, sent: true, reason: 'sold_out' });
    }
    return;
  }
  if (text.includes('你带着货物离开了流浪商人')) {
    emit('shop_left_confirm', { gold: state.hud.gold, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
  }
}
async function runShop(reason) {
  const s = state.shop;
  if (s.seq || state.exiting) return;
  s.seq = true;
  s.active = true;
  s.forceLeave = false;
  s.enteredAt = Date.now();
  s.enterCount++;
  const arriveRoom = roomAt(bot?.entity?.position)?.name ?? null;
  emit('shop_enter', {
    reason, room: arriveRoom, gold: state.hud.gold, shop_buy: cfg.shopBuy,
    position: posObj(bot?.entity?.position),
  });
  try {
    await sleep(1500);
    const slots = cfg.shopBuy <= 0 ? [] : [1, 2, 3].slice(0, Math.min(3, cfg.shopBuy));
    if (slots.length === 0) {
      emit('shop_buy', { slot: 0, item: null, cost: 0, sent: false, bought: false, reason: 'shop_buy_0', gold_before: state.hud.gold, gold_after: state.hud.gold, position: posObj(bot?.entity?.position) });
    }
    for (const slot of slots) {
      if (state.goal || state.defeat || state.exiting) break;
      if (s.forceLeave) break;
      const item = SHOP_ITEMS[slot];
      const goldBefore = state.hud.gold;
      const relicsBefore = state.hud.relics;
      const hpBefore = state.hud.hp;
      if (goldBefore != null && goldBefore < item.cost) {
        emit('shop_buy', {
          slot, item: item.name, cost: item.cost, sent: false, bought: false, reason: 'insufficient_gold',
          gold_before: goldBefore, gold_after: goldBefore, hud_relics_before: relicsBefore, hud_relics_after: relicsBefore,
          note: 'HUD gold below cost; trigger not sent', position: posObj(bot?.entity?.position),
        });
        s.buys.push({ slot, item: item.name, cost: item.cost, bought: false, sent: false, reason: 'insufficient_gold', goldBefore, goldAfter: goldBefore });
        continue;
      }
      s.inflight = { slot, item: item.name, cost: item.cost, goldBefore, relicsBefore, hpBefore, at: Date.now(), resolved: false };
      sendChat(`/trigger ${item.trigger} set 1`, 'shop');
      await sleep(1500);
      if (s.inflight && !s.inflight.resolved && s.inflight.slot === slot && s.inflight.at === state.shop.inflight?.at) {
        // no explicit server message arrived within 1.5s; infer from HUD
        const inf = s.inflight;
        inf.resolved = true;
        s.inflight = null;
        const goldAfter = state.hud.gold;
        const relicsAfter = state.hud.relics;
        const hpAfter = state.hud.hp;
        const goldSpent = goldBefore != null && goldAfter != null ? goldBefore - goldAfter : null;
        const relicGained = relicsBefore != null && relicsAfter != null ? relicsAfter - relicsBefore : null;
        const hpGained = hpBefore != null && hpAfter != null ? hpAfter - hpBefore : null;
        let bought = null;
        let reason = 'unconfirmed';
        if (goldSpent != null && goldSpent >= item.cost) { bought = true; reason = 'gold_spent'; }
        else if (slot === 1 && relicGained != null && relicGained >= 1) { bought = true; reason = 'relic_gained'; }
        else if (slot === 3 && hpGained != null && hpGained >= 1) { bought = true; reason = 'hp_gained'; }
        else if (goldSpent === 0) { bought = false; reason = 'no_gold_change'; }
        emit('shop_buy', {
          slot, item: item.name, cost: item.cost, sent: true, bought, reason,
          gold_before: goldBefore, gold_after: goldAfter,
          hud_relics_before: relicsBefore, hud_relics_after: relicsAfter,
          hud_hp_before: hpBefore, hud_hp_after: hpAfter,
          note: 'inferred from HUD after server message timeout', position: posObj(bot?.entity?.position),
        });
        s.buys.push({ slot, item: item.name, cost: item.cost, bought, sent: true, reason, goldBefore, goldAfter });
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
  if (text.includes('首领已陨落') || text.includes('第二幕 · 余烬回廊') || text.includes('第二幕·余烬回廊')) { onGoal(text, source); return; }
  if (text.includes('深渊吞没了你') || text.includes('悬赏结算')) { onDefeat(text, source); return; }
  if (text.includes('[驱动]')) { handleAssist(text); return; }
  if (state.mode !== 'running') return;

  // shop side messages (only while a shop sequence is active)
  if (state.shop.seq || state.shop.active) noteShopMessage(text);

  // prompts: draft / fork / event
  notePrompt(text, source);

  // start confirmation
  if (text.includes('选择一张起始秘卷') || text.includes('选择秘卷') || text.includes('点击 [ 选择 ]')) state.started = true;

  // titles / openers
  if (source === 'title:title' || source === 'title:subtitle') {
    if (text === '悬赏深渊') state.started = true;
    if (text === '前路已开') state.started = true;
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
  });
  const lingerMs = Math.max(1000, Math.min(cfg.linger, 3) * 1000);
  clearTimeout(state.lingerTimer);
  state.lingerTimer = setTimeout(() => finish(3, 'defeat'), lingerMs);
}

// ---- combat ----------------------------------------------------------------------------------
function combatTick() {
  if (!bot?.entity) return;
  if (state.mode !== 'running' || state.goal || state.defeat || state.exiting || state.dead) return;

  // kill accounting: a tracked target disappeared from entities
  if (state.lastTargetId != null && !bot.entities[state.lastTargetId]) {
    state.kills++;
    emit('kill', { kills: state.kills, target_name: state.lastTargetName, room: state.room?.name ?? null, position: posObj(bot.entity.position), health: bot.health });
    state.lastTargetId = null;
    state.lastTargetName = null;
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
  if (state.walk.active) return; // walk loop owns movement; hostile check in walkTick cancels walk
  if (state.eating || state.skillBusy) { setMove(false); return; }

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
  const tp = target.position;
  const dist = Math.hypot(tp.x - p.x, tp.z - p.z);
  const now = Date.now();
  if (dist > 0.01 && now - state.lastAimAt > 120) {
    state.lastAimAt = now;
    const h = Math.max(0.4, (target.height ?? 1.8) * 0.7);
    try { bot.lookAt(bot.entity.position.offset(tp.x - p.x, (tp.y + h) - p.y, tp.z - p.z), true); } catch { /* ignore */ }
  }
  const wantMove = dist > cfg.stopDist;
  setMove(wantMove, { sprint: dist > 4.5 });
  if (wantMove) {
    if (!state.combatLastPos || Math.hypot(p.x - state.combatLastPos.x, p.z - state.combatLastPos.z) > 0.5) {
      state.combatLastPos = { x: p.x, z: p.z };
      state.combatProgressAt = now;
    } else if (now - (state.combatProgressAt || now) > 1200) {
      state.combatProgressAt = now;
      jumpFor(380);
      emit('combat_jump', { target: target.name, distance: round2(dist), position: posObj(p) });
    }
  } else {
    state.combatProgressAt = now;
    state.combatLastPos = { x: p.x, z: p.z };
  }
  // melee
  if (dist <= cfg.radius && now >= state.nextSwingAt) {
    state.nextSwingAt = now + cfg.swingMs;
    try { bot.attack(target); state.swings++; } catch { /* ignore */ }
  }
  // rod skill (right click)
  if (cfg.skill && dist <= 3.8 && now >= state.nextSkillAt && findHotbarSlot('fishing_rod') >= 0 && !state.skillBusy) castSkill(target);
  // golden apple
  if (cfg.heal && bot.health <= cfg.healAt && now >= state.nextHealAt && !state.eating && findHotbarSlot('golden_apple') >= 0) eatGolden();
}
async function castSkill(target) {
  if (state.skillBusy || state.eating || state.exiting) return;
  const slot = findHotbarSlot('fishing_rod');
  if (slot < 0) return;
  state.skillBusy = true;
  state.nextSkillAt = Date.now() + 2600;
  setMove(false);
  try {
    await bot.setQuickBarSlot(slot);
    emit('skill_cast', { target: target?.name ?? null, health: bot.health, slot });
    bot.activateItem();
    await sleep(200);
    bot.activateItem();
    await sleep(120);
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
  state.nextHealAt = Date.now() + 1800;
  setMove(false);
  try {
    await bot.setQuickBarSlot(slot);
    emit('heal_start', { health: bot.health, slot });
    await bot.consume();
    emit('heal_done', { health: bot.health });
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
    if (room) state.walk.wanted = false;
  }
  if (room && state.mode === 'running' && room.name !== 'camp') state.started = true;

  // start retry / failure
  if (state.mode === 'running' && state.startAt && !state.started) {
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
  if (state.walk.wanted && !state.walk.active && state.mode === 'running' && !state.goal && !state.defeat) {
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
    shop: {
      entered: state.shop.enterCount,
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
  emit('start_sent', { via, attempt: cfg.attempt, room: state.room?.name ?? null, position: posObj(bot?.entity?.position) });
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
