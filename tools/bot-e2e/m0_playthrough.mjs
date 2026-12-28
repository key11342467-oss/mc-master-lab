#!/usr/bin/env node
// M0-6 self-driving Mineflayer client for Bounty Abyss V3 (Act 1).
//
// Plays a full Act 1 through the real 1.20.1 protocol: joins offline, waits for
// the driver's `start` command on stdin, then
//   lobby -> /trigger ab_start set 1 -> auto-pick draft options (default 1)
//   -> auto-melee nearest hostile mob in the arena (sword, hotbar slot 0)
//   -> auto-cast the class-1 skill "余震" (fishing rod, hotbar slot 8)
//   -> auto-eat a golden apple (hotbar slot 2) when health is low
//   -> across stage 1, stage 2, the fork (fight / elite / rest / event / shop)
//   -> stage 3 boss -> Act 2 reward draft.
// It stops by itself when it sees the Act-2 reward title "首领已陨落" (exit 0)
// or the defeat title "深渊吞没了你" (exit 3). All signals are emitted as JSONL
// to stdout and (with --log) appended to a file.
//
// stdin control lines (written by the driver / a human):
//   start                send "/trigger ab_start set 1" (mode -> running)
//   pick <1|2|3>         manually trigger a draft/route/event pick
//   leave                manually send "/trigger ab_leave set 1" (shop)
//   status               emit a status snapshot
//   quit                 disconnect and exit 0
//
// Exit codes: 0 goal reached (or normal shutdown), 1 connection/startup error,
//             2 bad CLI usage, 3 defeat (深渊吞没了你), 4 hard timeout.

import fs from 'node:fs'
import path from 'node:path'
import readline from 'node:readline'
import process from 'node:process'
import mineflayer from 'mineflayer'

const HELP = `m0_playthrough.mjs - self-driving Mineflayer client for Bounty Abyss V3 Act 1

Options:
  --host <host>          server host (default 127.0.0.1)
  --port <port>          server port (default 25567)
  --username <name>      offline-mode username (default M0Bot)
  --version <version>    Minecraft version (default 1.20.1)
  --timeout <seconds>    hard timeout for the whole session (default 180)
  --log <file>           append JSONL events to this file
  --pick <1|2|3>         draft/route/event option to pick (default 1)
  --swing-ms <ms>        melee swing interval (default 600)
  --radius <blocks>      attack when the target is within this distance (default 2.9)
  --stop-dist <blocks>   stop walking toward the target at this distance (default 1.7)
  --aggro <blocks>       ignore hostiles farther than this (default 18)
  --heal-at <hp>         eat a golden apple when health <= this (default 10)
  --no-skill             do not cast the fishing-rod skill
  --no-heal              do not eat golden apples
  --auto-start           send /trigger ab_start set 1 automatically after spawn
  --linger <seconds>     keep the connection open after goal/defeat for driver
                         cleanup (default 10)
  --help

Event types (JSONL, "type" field):
  config, ready, login, spawn, respawn, end, kicked, error, death,
  message, chat, actionbar, actionbar_raw, raw_actionbar, title, title_times,
  title_clear, entity_spawn, entity_dead, entity_gone, hit, hurt, heal_strike,
  start_sent, pick, leave, attack_target, swing, attack_error, skill_cast,
  skill_unavailable, skill_error, heal_start, heal_done, heal_error, stuck_jump,
  status, goal_reached, defeat, timeout, shutdown
`

function parseArgs (argv) {
  const cfg = {
    host: '127.0.0.1',
    port: 25567,
    username: 'M0Bot',
    version: '1.20.1',
    timeout: 180,
    log: null,
    pick: 1,
    swingMs: 600,
    radius: 2.9,
    stopDist: 1.7,
    aggro: 18,
    healAt: 10,
    skill: true,
    heal: true,
    autoStart: false,
    linger: 10
  }
  const num = (name, v) => {
    const n = Number(v)
    if (!Number.isFinite(n)) { console.error(`invalid number for ${name}: ${v}`); process.exit(2) }
    return n
  }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    const next = () => {
      if (i + 1 >= argv.length) { console.error(`missing value for ${a}`); process.exit(2) }
      return argv[++i]
    }
    switch (a) {
      case '--host': cfg.host = next(); break
      case '--port': cfg.port = num(a, next()); break
      case '--username': cfg.username = next(); break
      case '--version': cfg.version = next(); break
      case '--timeout': cfg.timeout = num(a, next()); break
      case '--log': cfg.log = next(); break
      case '--pick': cfg.pick = num(a, next()); if (![1, 2, 3].includes(cfg.pick)) { console.error('pick must be 1|2|3'); process.exit(2) } break
      case '--swing-ms': cfg.swingMs = num(a, next()); break
      case '--radius': cfg.radius = num(a, next()); break
      case '--stop-dist': cfg.stopDist = num(a, next()); break
      case '--aggro': cfg.aggro = num(a, next()); break
      case '--heal-at': cfg.healAt = num(a, next()); break
      case '--no-skill': cfg.skill = false; break
      case '--no-heal': cfg.heal = false; break
      case '--auto-start': cfg.autoStart = true; break
      case '--linger': cfg.linger = num(a, next()); break
      case '--help': case '-h': console.log(HELP); process.exit(0); break
      default: console.error(`unknown argument: ${a}\n\n${HELP}`); process.exit(2)
    }
  }
  return cfg
}

const cfg = parseArgs(process.argv.slice(2))
if (cfg.log) {
  fs.mkdirSync(path.dirname(path.resolve(cfg.log)), { recursive: true })
  try { fs.unlinkSync(path.resolve(cfg.log)) } catch {}
}

const HOSTILE = new Set([
  'zombie', 'husk', 'drowned', 'skeleton', 'stray', 'spider', 'cave_spider',
  'ravager', 'zombie_villager', 'wither_skeleton', 'creeper', 'witch',
  'pillager', 'vindicator', 'evoker', 'vindicator', 'slime', 'magma_cube',
  'blaze', 'enderman', 'silverfish', 'phantom', 'hoglin', 'zoglin'
])

let exiting = false
function emit (type, data = {}) {
  const ev = { t: new Date().toISOString(), type, ...data }
  const line = JSON.stringify(ev)
  if (cfg.log) { try { fs.appendFileSync(cfg.log, line + '\n') } catch {} }
  process.stdout.write(line + '\n')
}

function sleep (ms) { return new Promise(resolve => setTimeout(resolve, ms)) }

// ---- state ------------------------------------------------------------------
const state = {
  mode: 'connecting', // connecting -> ready -> running -> goal|defeat -> done
  spawnedOnce: false,
  dead: false,
  goal: false,
  defeat: false,
  moving: false,
  jumpTimer: null,
  eating: false,
  skillBusy: false,
  targetId: null,
  lastAimAt: 0,
  nextSwingAt: 0,
  nextSkillAt: 0,
  nextHealAt: 0,
  lastPickAt: 0,
  lastLeaveAt: 0,
  lastStatusAt: 0,
  swings: 0,
  hits: 0,
  hurts: 0,
  lastTitle: '',
  lastSubtitle: '',
  lastPickPrompt: '',
  pickCount: 0,
  goalAt: null,
  defeatAt: null,
  ended: false
}
let goalTimer = null
let defeatTimer = null
let loopTimer = null
let readyTimer = null

function countItem (name) {
  try {
    return bot.inventory.items().filter(i => i.name === name).reduce((a, i) => a + i.count, 0)
  } catch { return 0 }
}

function heldName () { return bot.heldItem ? bot.heldItem.name : null }

function sendChat (text, via) {
  emit('send_chat', { message: text, via: via || 'bot' })
  try { bot.chat(text) } catch (e) { emit('error', { message: 'chat failed: ' + (e && e.message) }) }
}

// NOTE: stopMove() only stops walking/jumping; it must NOT clear the combat
// loop timer. castSkill()/eatGolden() call it to stand still for the ~0.2-1.8 s
// animation; stopping the loop there froze the bot forever (first run: after
// the first skill cast the bot never swung or moved again and was beaten to
// death with swings=0).  Only stopLoop() (finish) clears the interval.
function stopMove () {
  setForward(false)
  clearJump()
}

function stopLoop () {
  if (loopTimer) { clearInterval(loopTimer); loopTimer = null }
}

function clearJump () {
  if (state.jumpTimer) { clearTimeout(state.jumpTimer); state.jumpTimer = null }
  try { bot.setControlState('jump', false) } catch {}
}

function setForward (v) {
  if (state.moving === v) return
  state.moving = v
  try { bot.setControlState('forward', v) } catch {}
}

// ---- connection -------------------------------------------------------------
const bot = mineflayer.createBot({
  host: cfg.host,
  port: cfg.port,
  username: cfg.username,
  version: cfg.version,
  auth: 'offline',
  hideErrors: false
})

emit('config', {
  host: cfg.host,
  port: cfg.port,
  username: cfg.username,
  version: cfg.version,
  timeoutSec: cfg.timeout,
  pick: cfg.pick,
  swingMs: cfg.swingMs,
  radius: cfg.radius,
  stopDist: cfg.stopDist,
  skill: cfg.skill,
  heal: cfg.heal,
  healAt: cfg.healAt,
  mineflayer: JSON.parse(fs.readFileSync(new URL('./node_modules/mineflayer/package.json', import.meta.url), 'utf8')).version,
  minecraftProtocol: JSON.parse(fs.readFileSync(new URL('./node_modules/minecraft-protocol/package.json', import.meta.url), 'utf8')).version
})

// Raw packets for title / chat / actionbar (the HUD uses `title @s actionbar`,
// which 1.20.1 sends as an `action_bar` packet; mineflayer does not surface that
// as an `actionBar` event, so we capture it raw for the evidence record).
const RAW_WANTED = new Set([
  'set_title_text', 'set_title_subtitle', 'set_title_time', 'clear_titles',
  'system_chat', 'action_bar', 'set_action_bar_text'
])
bot._client.on('packet', (data, meta) => {
  if (!meta || !RAW_WANTED.has(meta.name)) return
  if (meta.name === 'system_chat') {
    // chat + actionbar share system_chat in some versions; keep only overlay=actionbar
    if (data && data.overlay) emit('raw_actionbar', { name: meta.name, content: data.content })
    return
  }
  if (meta.name === 'action_bar' || meta.name === 'set_action_bar_text') {
    emit('raw_actionbar', { name: meta.name, content: data && data.text ? data.text : data })
  }
})

bot.once('login', () => emit('login', { username: bot.username, version: bot.version }))
bot.on('spawn', () => {
  const isFirst = !state.spawnedOnce
  state.spawnedOnce = true
  emit(isFirst ? 'spawn' : 'respawn_spawn', {
    position: bot.entity && bot.entity.position,
    health: bot.health,
    food: bot.food,
    gameMode: bot.game && bot.game.gameMode
  })
  if (isFirst) {
    if (readyTimer) clearTimeout(readyTimer)
    readyTimer = setTimeout(() => {
      if (state.mode !== 'connecting') return
      state.mode = 'ready'
      const items = []
      try {
        for (const it of bot.inventory.items()) items.push(`${it.name}x${it.count}`)
      } catch {}
      emit('ready', {
        username: bot.username,
        version: bot.version,
        position: bot.entity && bot.entity.position,
        health: bot.health,
        heldItem: heldName(),
        inventory: items,
        quickBarSlot: bot.quickBarSlot
      })
      if (cfg.autoStart) sendStart('auto-start')
    }, 900)
  }
})

bot.on('end', (reason) => {
  emit('end', { reason: String(reason), mode: state.mode })
  if (!exiting) finish(1)
})
bot.on('kicked', (reason, loggedIn) => emit('kicked', { reason: String(reason), loggedIn }))
bot.on('error', (err) => emit('error', { message: err && err.message, stack: err && err.stack }))
bot.on('death', () => {
  state.dead = true
  stopMove()
  emit('death', { position: bot.entity && bot.entity.position, health: bot.health })
})
bot.on('respawn', () => {
  emit('respawn', { position: bot.entity && bot.entity.position, health: bot.health })
})

// ---- inbound chat / titles / actionbar --------------------------------------
bot.on('message', (jsonMsg, position) => {
  const text = jsonMsg.toString()
  emit('message', { position, text })
  handleServerText(text, 'message')
})
bot.on('chat', (username, message) => emit('chat', { username, message }))
bot.on('actionBar', (jsonMsg) => {
  const text = jsonMsg.toString()
  emit('actionbar', { text })
})
bot.on('title', (text, kind) => {
  const clean = String(text).replace(/§./g, '')
  emit('title', { kind, text: clean })
  if (kind === 'title') state.lastTitle = clean
  if (kind === 'subtitle') state.lastSubtitle = clean
  handleServerText(clean, 'title:' + kind)
})
bot.on('title_times', (fadeIn, stay, fadeOut) => emit('title_times', { fadeIn, stay, fadeOut }))
bot.on('title_clear', () => emit('title_clear', {}))

// ---- entities / combat feedback ---------------------------------------------
bot.on('entitySpawn', (entity) => {
  if (entity === bot.entity) return
  if (!HOSTILE.has(entity.name)) return
  emit('entity_spawn', { id: entity.id, name: entity.name, displayName: entity.displayName, pos: entity.position })
})
bot.on('entityHurt', (entity, source) => {
  if (!entity || !bot.entity) return
  if (entity === bot.entity) {
    state.hurts++
    emit('hurt', { botHealth: +Number(bot.health).toFixed(1), source: source && source.name ? source.name : null })
    return
  }
  if (HOSTILE.has(entity.name) && source === bot.entity) {
    state.hits++
    emit('hit', { n: state.hits, id: entity.id, name: entity.name, displayName: entity.displayName })
  }
})
bot.on('entityGone', (entity) => {
  if (!entity || entity === bot.entity || !HOSTILE.has(entity.name)) return
  emit('entity_gone', { id: entity.id, name: entity.name, displayName: entity.displayName })
})
bot.on('entityDead', (entity) => {
  if (!entity || entity === bot.entity || !HOSTILE.has(entity.name)) return
  emit('entity_dead', { id: entity.id, name: entity.name, displayName: entity.displayName })
})

// ---- server text driven state machine ---------------------------------------
function handleServerText (text, source) {
  if (state.goal || state.defeat || state.ended) return
  // 1) Act-2 reward title (also tolerate the Act-2 intro title as fallback)
  if (text.includes('首领已陨落') || text.includes('第二幕 · 余烬回廊')) {
    onGoal(text, source)
    return
  }
  // 2) Defeat
  if (text.includes('深渊吞没了你') || text.includes('悬赏结算')) {
    onDefeat(text, source)
    return
  }
  // 3) Draft / route / event prompt: "点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 ..."
  if (text.includes('/trigger ab_pick1/2/3')) {
    state.lastPickPrompt = text
    schedulePick(source)
    return
  }
  // 4) Shop: clickable [ 离开商店 ] / text 离开商店 (no "输入 /trigger ab_leave" hint)
  if (text.includes('离开商店')) {
    scheduleLeave(source)
    return
  }
  if (source === 'title:title' && text.includes('流浪商人')) scheduleLeave(source)
}

function schedulePick (source) {
  if (state.mode !== 'running' || state.goal || state.defeat) return
  const now = Date.now()
  if (now - state.lastPickAt < 1600) return
  state.lastPickAt = now
  setTimeout(() => {
    if (state.mode !== 'running' || state.goal || state.defeat || state.ended) return
    state.pickCount++
    emit('pick', { option: cfg.pick, pickCount: state.pickCount, prompt: state.lastPickPrompt, source })
    sendChat(`/trigger ab_pick${cfg.pick} set 1`, 'auto-pick')
  }, 220)
}

function scheduleLeave (source) {
  if (state.mode !== 'running' || state.goal || state.defeat) return
  const now = Date.now()
  if (now - state.lastLeaveAt < 1600) return
  state.lastLeaveAt = now
  setTimeout(() => {
    if (state.mode !== 'running' || state.goal || state.defeat || state.ended) return
    emit('leave', { reason: 'shop', source })
    sendChat('/trigger ab_leave set 1', 'auto-leave')
  }, 300)
}

function onGoal (text, source) {
  if (state.goal || state.ended) return
  state.goal = true
  state.goalAt = new Date().toISOString()
  stopMove()
  emit('goal_reached', {
    evidence: text,
    source,
    title: state.lastTitle,
    subtitle: state.lastSubtitle,
    lastPickPrompt: state.lastPickPrompt,
    position: bot.entity && bot.entity.position,
    health: bot.health ? +Number(bot.health).toFixed(1) : null,
    heldItem: heldName()
  })
  if (goalTimer) clearTimeout(goalTimer)
  goalTimer = setTimeout(() => { if (!exiting) finish(0) }, Math.max(1, cfg.linger) * 1000)
}

function onDefeat (text, source) {
  if (state.defeat || state.ended) return
  state.defeat = true
  state.defeatAt = new Date().toISOString()
  stopMove()
  emit('defeat', {
    evidence: text,
    source,
    title: state.lastTitle,
    subtitle: state.lastSubtitle,
    position: bot.entity && bot.entity.position,
    health: bot.health ? +Number(bot.health).toFixed(1) : null
  })
  if (defeatTimer) clearTimeout(defeatTimer)
  defeatTimer = setTimeout(() => { if (!exiting) finish(3) }, Math.max(1, cfg.linger) * 1000)
}

// ---- combat loop ------------------------------------------------------------
function pickTarget () {
  if (!bot.entity) return null
  const me = bot.entity.position
  let best = null
  let bestD = Infinity
  for (const e of Object.values(bot.entities)) {
    if (!e || e === bot.entity || e.id === bot.entity.id) continue
    if (!HOSTILE.has(e.name)) continue
    if (e.isValid === false) continue
    if (!e.position || !Number.isFinite(e.position.x)) continue
    const d = e.position.distanceTo(me)
    if (d > cfg.aggro) continue
    if (d < bestD) { bestD = d; best = e }
  }
  return best ? { entity: best, dist: bestD } : null
}

function startLoop () {
  if (loopTimer) return
  loopTimer = setInterval(tick, 50)
}

function tick () {
  const now = Date.now()
  if (!bot.entity || state.mode !== 'running' || state.goal || state.defeat || state.ended || state.dead) {
    setForward(false)
    return
  }
  if (bot.health <= 0) { setForward(false); return }
  if (state.eating || state.skillBusy) { setForward(false); return }

  const t = pickTarget()
  if (!t) {
    setForward(false)
    if (state.targetId !== null) {
      state.targetId = null
      emit('target_none', { botHealth: +Number(bot.health).toFixed(1), position: bot.entity.position })
    }
    return
  }
  const target = t.entity
  const dist = t.dist
  if (state.targetId !== target.id) {
    state.targetId = target.id
    emit('attack_target', {
      id: target.id,
      name: target.name,
      displayName: target.displayName,
      dist: +dist.toFixed(2),
      botHealth: +Number(bot.health).toFixed(1)
    })
  }

  // Aim at the target's chest (throttled; vanilla melee does not validate yaw,
  // but a real client aims, and lookAt also sets our walking direction).
  if (now - state.lastAimAt >= 120) {
    state.lastAimAt = now
    const h = target.height || 1.8
    try { bot.lookAt(target.position.offset(0, h * 0.72, 0), true).catch(() => {}) } catch {}
  }

  // Walk toward the target until we are in melee range.
  const wantMove = dist > cfg.stopDist
  setForward(wantMove)
  if (wantMove) {
    if (!state.lastPosAt || now - state.lastPosAt >= 1200) {
      if (state.lastPos && bot.entity.position.distanceTo(state.lastPos) < 0.55 && dist > 3.0) {
        emit('stuck_jump', { dist: +dist.toFixed(2) })
        try { bot.setControlState('jump', true) } catch {}
        if (state.jumpTimer) clearTimeout(state.jumpTimer)
        state.jumpTimer = setTimeout(() => {
          state.jumpTimer = null
          try { bot.setControlState('jump', false) } catch {}
        }, 400)
      }
      state.lastPos = bot.entity.position.clone()
      state.lastPosAt = now
    }
  } else {
    state.lastPos = null
    state.lastPosAt = now
  }

  // Melee swing (server-side damage uses the held item -> keep the sword in hand).
  if (dist <= cfg.radius && now >= state.nextSwingAt) {
    state.nextSwingAt = now + cfg.swingMs
    try {
      bot.attack(target)
      state.swings++
      emit('swing', {
        n: state.swings,
        id: target.id,
        name: target.name,
        dist: +dist.toFixed(2),
        botHealth: +Number(bot.health).toFixed(1)
      })
    } catch (e) {
      emit('attack_error', { message: String(e && e.message || e) })
    }
  }

  // Class-1 active skill "余震": fishing rod (hotbar 8) right click, 5 s cooldown,
  // 4 dmg AoE within 4 blocks. Switch to rod only for the cast, then back.
  if (cfg.skill && !state.skillBusy && !state.eating && dist <= 3.8 && now >= state.nextSkillAt) {
    state.skillBusy = true
    state.nextSkillAt = now + 5200
    castSkill(target).catch(() => {})
  }

  // Golden apple (hotbar 2): 1.6 s eat, absorption + regen II.
  if (cfg.heal && !state.eating && !state.skillBusy && now >= state.nextHealAt && bot.health <= cfg.healAt) {
    const apples = countItem('golden_apple')
    if (apples > 0) {
      state.eating = true
      state.nextHealAt = now + 2500
      eatGolden(apples).catch(() => {})
    }
  }
}

async function castSkill (target) {
  stopMove()
  try {
    bot.setQuickBarSlot(8)
    await sleep(100)
    if (heldName() !== 'fishing_rod') {
      emit('skill_unavailable', { held: heldName() })
      return
    }
    const before = target.position.distanceTo(bot.entity.position)
    bot.activateItem() // cast bobber -> awardStat used:fishing_rod -> ab_use -> 余震
    emit('skill_cast', {
      skill: '余震',
      item: 'fishing_rod',
      targetId: target.id,
      target: target.name,
      dist: +before.toFixed(2),
      botHealth: +Number(bot.health).toFixed(1)
    })
    await sleep(200)
    // Reel in: also a fishing-rod "use" on some branches; harmless if it double-counts
    // (the datapack ignores uses while ab_cooldown > 0).
    try { bot.activateItem() } catch {}
    await sleep(80)
  } catch (e) {
    emit('skill_error', { message: String(e && e.message || e) })
  } finally {
    try { bot.setQuickBarSlot(0) } catch {}
    state.skillBusy = false
  }
}

async function eatGolden (applesBefore) {
  stopMove()
  emit('heal_start', {
    item: 'golden_apple',
    applesBefore,
    botHealth: +Number(bot.health).toFixed(1),
    position: bot.entity.position
  })
  try {
    bot.setQuickBarSlot(2)
    await sleep(150)
    if (heldName() !== 'golden_apple') throw new Error('golden_apple not held: ' + heldName())
    await bot.consume()
    emit('heal_done', {
      item: 'golden_apple',
      applesLeft: countItem('golden_apple'),
      botHealth: +Number(bot.health).toFixed(1)
    })
  } catch (e) {
    emit('heal_error', { message: String(e && e.message || e) })
  } finally {
    try { bot.setQuickBarSlot(0) } catch {}
    state.eating = false
    state.nextHealAt = Date.now() + 1200
  }
}

// ---- driver commands --------------------------------------------------------
function sendStart (via) {
  if (state.goal || state.defeat) return
  state.mode = 'running'
  emit('start_sent', { via })
  sendChat('/trigger ab_start set 1', via || 'stdin')
  startLoop()
}

function emitStatus () {
  if (!bot.entity) return emit('status', { spawned: false })
  const nearby = Object.values(bot.entities)
    .filter(e => e && e !== bot.entity && e.position)
    .map(e => ({ id: e.id, name: e.name, displayName: e.displayName, type: e.type, dist: +e.position.distanceTo(bot.entity.position).toFixed(2) }))
    .sort((a, b) => a.dist - b.dist)
    .slice(0, 10)
  emit('status', {
    mode: state.mode,
    position: bot.entity.position,
    health: bot.health ? +Number(bot.health).toFixed(1) : bot.health,
    food: bot.food,
    heldItem: heldName(),
    quickBarSlot: bot.quickBarSlot,
    swings: state.swings,
    hits: state.hits,
    hurts: state.hurts,
    targetId: state.targetId,
    nearby
  })
}

const rl = readline.createInterface({ input: process.stdin, terminal: false })
rl.on('line', (line) => {
  const text = line.trim()
  if (!text) return
  if (text === 'start') {
    sendStart('stdin')
  } else if (text.startsWith('pick ')) {
    const n = Number(text.slice('pick '.length))
    if (![1, 2, 3].includes(n)) return emit('error', { message: 'pick expects 1|2|3' })
    state.pickCount++
    emit('pick', { option: n, pickCount: state.pickCount, prompt: state.lastPickPrompt, source: 'stdin' })
    sendChat(`/trigger ab_pick${n} set 1`, 'stdin-pick')
  } else if (text === 'leave') {
    emit('leave', { reason: 'shop', source: 'stdin' })
    sendChat('/trigger ab_leave set 1', 'stdin-leave')
  } else if (text === 'status') {
    emitStatus()
  } else if (text === 'quit' || text === 'stop') {
    finish(0)
  } else if (text.startsWith('chat ')) {
    sendChat(text.slice('chat '.length), 'stdin')
  } else if (text === 'help') {
    emit('help', { text: 'start | pick <1|2|3> | leave | status | quit | chat <text>' })
  } else {
    emit('unknown_command', { text })
  }
})

// ---- status heartbeat -------------------------------------------------------
setInterval(() => {
  if (state.mode !== 'running' || state.goal || state.defeat || state.ended) return
  const now = Date.now()
  if (now - state.lastStatusAt < 2000) return
  state.lastStatusAt = now
  emitStatus()
}, 500).unref()

// ---- shutdown / timeout -----------------------------------------------------
function finish (code) {
  if (exiting) return
  exiting = true
  state.ended = true
  stopMove()
  stopLoop()
  if (goalTimer) { clearTimeout(goalTimer); goalTimer = null }
  if (defeatTimer) { clearTimeout(defeatTimer); defeatTimer = null }
  if (readyTimer) { clearTimeout(readyTimer); readyTimer = null }
  emit('shutdown', { code, mode: state.mode })
  try { bot.quit('m0_playthrough finished') } catch {}
  setTimeout(() => process.exit(code), 700)
}

setTimeout(() => {
  emit('timeout', { timeoutSec: cfg.timeout, mode: state.mode, swings: state.swings, hits: state.hits })
  finish(4)
}, cfg.timeout * 1000)
