#!/usr/bin/env node
// Real-client E2E harness for the "Bounty Abyss" datapack.
// Uses mineflayer (high-level bot) on top of minecraft-protocol/minecraft-data.
// Logs every relevant inbound signal as JSONL to stdout and (optionally) a file.
//
// Usage:
//   node bot-e2e.mjs --host 127.0.0.1 --port 25567 --username AbyssBot --version 1.20.1 --timeout 120 --log events.jsonl
//
// stdin control lines (written by an orchestrator or a human):
//   chat <message>            send chat/command, e.g. "chat /trigger ab_start set 1"
//   attack <entityName> [ms]  melee nearest entity whose name/username matches (e.g. zombie)
//   status                    emit position/health/nearby entities
//   quit                      disconnect and exit
//
// Optional auto flags (handy for a standalone smoke run):
//   --auto-start              send /trigger ab_start set 1 shortly after spawn
//   --auto-pick <1|2|3>       send /trigger ab_pickN set 1 when the draft prompt appears
//   --auto-attack             after the pick, attack the nearest zombie for --attack-ms
//
// Exit codes: 0 normal shutdown, 1 connection/startup error, 2 bad CLI usage.

import fs from 'node:fs'
import path from 'node:path'
import readline from 'node:readline'
import process from 'node:process'
import mineflayer from 'mineflayer'

const HELP = `bot-e2e.mjs - mineflayer real-client probe for Bounty Abyss (Java 1.20.1)

Required:
  --host <host>            server host (default 127.0.0.1)
  --port <port>            server port (default 25567)
  --username <name>        offline-mode username (default AbyssBot)
  --version <version>      Minecraft version (default 1.20.1)

Other:
  --timeout <seconds>      hard timeout for the whole session (default 120)
  --log <file>             append JSONL events to this file
  --auto-start             send "/trigger ab_start set 1" after spawn
  --auto-pick <1|2|3>      pick that draft option when the draft prompt appears
  --auto-attack            after auto-pick, attack nearest zombie
  --attack-ms <ms>         attack duration for --auto-attack (default 15000)
  --help

Event types (JSONL, "type" field):
  login, spawn, end, kicked, error, death, respawn, entity_spawn, entity_dead,
  message, chat, actionbar, title, title_times, title_clear, sound, raw_packet,
  send_chat, attack_start, attack_target, attack_swing, attack_end, status,
  auto_start, auto_pick, timeout, shutdown
`

function parseArgs (argv) {
  const cfg = {
    host: '127.0.0.1',
    port: 25567,
    username: 'AbyssBot',
    version: '1.20.1',
    timeout: 120,
    log: null,
    autoStart: false,
    autoPick: 0,
    autoAttack: false,
    attackMs: 15000
  }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    const next = () => {
      if (i + 1 >= argv.length) {
        console.error(`missing value for ${a}`)
        process.exit(2)
      }
      return argv[++i]
    }
    switch (a) {
      case '--host': cfg.host = next(); break
      case '--port': cfg.port = Number(next()); break
      case '--username': cfg.username = next(); break
      case '--version': cfg.version = next(); break
      case '--timeout': cfg.timeout = Number(next()); break
      case '--log': cfg.log = next(); break
      case '--auto-start': cfg.autoStart = true; break
      case '--auto-pick': cfg.autoPick = Number(next()); break
      case '--auto-attack': cfg.autoAttack = true; break
      case '--attack-ms': cfg.attackMs = Number(next()); break
      case '--help': case '-h': console.log(HELP); process.exit(0); break
      default:
        console.error(`unknown argument: ${a}\n\n${HELP}`)
        process.exit(2)
    }
  }
  if (!Number.isFinite(cfg.port) || !Number.isFinite(cfg.timeout) || !Number.isFinite(cfg.attackMs)) {
    console.error('port/timeout/attack-ms must be numbers')
    process.exit(2)
  }
  return cfg
}

const cfg = parseArgs(process.argv.slice(2))
if (cfg.log) fs.mkdirSync(path.dirname(path.resolve(cfg.log)), { recursive: true })

function sanitize (value, depth = 0) {
  if (value === null || value === undefined) return null
  if (typeof value === 'bigint') return value.toString()
  if (typeof value === 'string') return value.length > 6000 ? value.slice(0, 6000) + `…<+${value.length - 6000} chars>` : value
  if (typeof value !== 'object') return value
  if (Buffer.isBuffer(value)) return `<Buffer ${value.length} bytes>`
  if (depth > 6) return '<max-depth>'
  if (Array.isArray(value)) return value.map(v => sanitize(v, depth + 1))
  if (typeof value.toJSON === 'function') return sanitize(value.toJSON(), depth + 1)
  const out = {}
  for (const [k, v] of Object.entries(value)) out[k] = sanitize(v, depth + 1)
  return out
}

let exiting = false
function emit (type, data = {}) {
  // spread data BEFORE type so a data field named "type" can never overwrite the event type
  const ev = { t: new Date().toISOString(), ...sanitize(data), type }
  const line = JSON.stringify(ev)
  if (cfg.log) fs.appendFileSync(cfg.log, line + '\n')
  process.stdout.write(line + '\n')
}

function finish (code) {
  if (exiting) return
  exiting = true
  emit('shutdown', { code })
  try { if (bot) bot.quit('e2e finished') } catch {}
  setTimeout(() => process.exit(code), 600)
}

const bot = mineflayer.createBot({
  host: cfg.host,
  port: cfg.port,
  username: cfg.username,
  version: cfg.version,
  auth: 'offline',
  // We want every packet to show up in raw logs; mineflayer has no "hide packet" option.
  hideErrors: false
})

emit('config', {
  host: cfg.host,
  port: cfg.port,
  username: cfg.username,
  version: cfg.version,
  timeoutSec: cfg.timeout,
  mineflayer: JSON.parse(fs.readFileSync(new URL('./node_modules/mineflayer/package.json', import.meta.url), 'utf8')).version,
  minecraftProtocol: JSON.parse(fs.readFileSync(new URL('./node_modules/minecraft-protocol/package.json', import.meta.url), 'utf8')).version,
  minecraftData: JSON.parse(fs.readFileSync(new URL('./node_modules/minecraft-data/package.json', import.meta.url), 'utf8')).version
})

// ---- raw packet capture ----------------------------------------------------
// Packet names below are the 1.20.1 (protocol 763) play.toClient names.
const RAW_PACKETS = new Set([
  'set_title_text', 'set_title_subtitle', 'set_title_time', 'clear_titles',
  'system_chat', 'action_bar', 'player_chat', 'profileless_chat', 'chat',
  'sound_effect', 'entity_sound_effect', 'stop_sound', 'named_sound_effect'
])
bot._client.on('packet', (data, meta) => {
  if (meta && RAW_PACKETS.has(meta.name)) emit('raw_packet', { name: meta.name, data })
})

// ---- lifecycle / connection ------------------------------------------------
bot.once('login', () => emit('login', { username: bot.username, version: bot.version }))
bot.on('spawn', () => {
  emit('spawn', {
    position: bot.entity && bot.entity.position,
    game: bot.game,
    health: bot.health,
    gameMode: bot.game && bot.game.gameMode
  })
})
bot.on('end', (reason) => { emit('end', { reason: String(reason) }); finish(0) })
bot.on('kicked', (reason, loggedIn) => emit('kicked', { reason: sanitize(reason), loggedIn }))
bot.on('error', (err) => emit('error', { message: err && err.message, stack: err && err.stack }))
bot.on('death', () => emit('death', { position: bot.entity && bot.entity.position }))
bot.on('respawn', () => emit('respawn', { position: bot.entity && bot.entity.position }))

// ---- chat / system chat / actionbar ---------------------------------------
// mineflayer emits 'message' for both systemChat and playerChat (with a position label)
// and 'actionBar' for system_chat packets flagged isActionBar.
bot.on('message', (jsonMsg, position) => {
  emit('message', { position, text: jsonMsg.toString(), motd: jsonMsg.toMotd ? jsonMsg.toMotd() : undefined })
})
bot.on('chat', (username, message) => emit('chat', { username, message }))
bot.on('actionBar', (jsonMsg, position) => emit('actionbar', { position, text: jsonMsg.toString(), source: 'system_chat.isActionBar' }))

// 1.20.1 (protocol 763) has a dedicated `action_bar` clientbound packet (0x46, field `text`)
// for `title @s actionbar ...`. mineflayer 4.39.1 only maps system_chat.isActionBar to its
// 'actionBar' event and has no handler for `action_bar`, so listen for the raw packet ourselves.
function componentToText (v) {
  if (v === null || v === undefined) return ''
  if (typeof v === 'string') return v
  if (typeof v === 'number' || typeof v === 'boolean') return String(v)
  if (Array.isArray(v)) return v.map(componentToText).join('')
  if (typeof v === 'object') {
    let out = ''
    if (typeof v.text === 'string') out += v.text
    else if (typeof v.translate === 'string') out += v.translate
    if (Array.isArray(v.with)) out += v.with.map(componentToText).join('')
    if (Array.isArray(v.extra)) out += v.extra.map(componentToText).join('')
    return out
  }
  return String(v)
}
bot._client.on('action_bar', (packet) => {
  let text = ''
  let parsed = null
  try {
    parsed = typeof packet.text === 'string' ? JSON.parse(packet.text) : packet.text
    text = componentToText(parsed)
  } catch {
    text = typeof packet.text === 'string' ? packet.text : ''
  }
  emit('actionbar', { source: 'action_bar', text, raw: packet.text, component: parsed })
})

// ---- title / subtitle / actionbar-ish title packets ------------------------
// 1.20.1 uses set_title_text / set_title_subtitle, handled by mineflayer as 'title'.
bot.on('title', (text, kind) => emit('title', { kind, text }))
bot.on('title_times', (fadeIn, stay, fadeOut) => emit('title_times', { fadeIn, stay, fadeOut }))
bot.on('title_clear', () => emit('title_clear', {}))

// ---- sound -----------------------------------------------------------------
bot.on('soundEffectHeard', (soundName, pt, volume, pitch) => {
  emit('sound', { event: 'soundEffectHeard', name: soundName, pos: pt, volume, pitch })
})
function lookupSoundName (id) {
  try {
    const sounds = bot.registry && bot.registry.sounds
    if (!sounds) return null
    if (Array.isArray(sounds)) {
      const hit = sounds.find(s => s && s.id === id)
      return hit ? hit.name : null
    }
    // minecraft-data: object keyed by numeric id string -> { id, name }
    const direct = sounds[id] || sounds[String(id)]
    if (direct && direct.name) return direct.name
    const arr = bot.registry.soundsArray
    if (Array.isArray(arr)) {
      const hit = arr.find(s => s && s.id === id)
      return hit ? hit.name : null
    }
  } catch {}
  return null
}
bot.on('hardcodedSoundEffectHeard', (soundId, category, pt, volume, pitch) => {
  emit('sound', { event: 'hardcodedSoundEffectHeard', id: soundId, name: lookupSoundName(soundId), category, pos: pt, volume, pitch })
})

// ---- entities --------------------------------------------------------------
bot.on('entitySpawn', (entity) => {
  if (entity === bot.entity) return
  emit('entity_spawn', { id: entity.id, name: entity.name, username: entity.username, displayName: entity.displayName, entityType: entity.type, pos: entity.position })
})
bot.on('entityDead', (entity) => {
  emit('entity_dead', { id: entity.id, name: entity.name, username: entity.username, displayName: entity.displayName, pos: entity.position })
  if (attackState && attackState.targetId === entity.id) finishAttack('target_dead')
})

// ---- auto flags ------------------------------------------------------------
let sentStart = false
let sentPick = false
function sendChat (text, label) {
  emit('send_chat', { message: text, via: label || 'stdin' })
  try { bot.chat(text) } catch (e) { emit('error', { message: 'chat failed: ' + e.message }) }
}

bot.once('spawn', () => {
  if (cfg.autoStart && !sentStart) {
    sentStart = true
    setTimeout(() => {
      emit('auto_start', {})
      sendChat('/trigger ab_start set 1', 'auto-start')
    }, 1000)
  }
})
bot.on('message', (jsonMsg) => {
  if (!cfg.autoPick || sentPick) return
  const text = jsonMsg.toString()
  if (text.includes('点击 [ 选择 ]') || text.includes('选择秘卷')) {
    sentPick = true
    setTimeout(() => {
      emit('auto_pick', { option: cfg.autoPick })
      sendChat(`/trigger ab_pick${cfg.autoPick} set 1`, 'auto-pick')
      if (cfg.autoAttack) setTimeout(() => attackNearest('zombie', cfg.attackMs, 8), 2500)
    }, 300)
  }
})

// ---- manual / orchestrator attack loop -------------------------------------
let attackState = null
function finishAttack (reason) {
  if (!attackState) return
  clearInterval(attackState.timer)
  const { name, targetId, swings } = attackState
  attackState = null
  emit('attack_end', { reason, target: name, targetId, swings })
}
function attackNearest (name, durationMs, radius = 8) {
  finishAttack('superseded')
  attackState = { name, targetId: null, swings: 0, deadline: Date.now() + durationMs, radius, timer: null }
  emit('attack_start', { target: name, durationMs, radius })
  attackState.timer = setInterval(() => {
    const st = attackState
    if (!st) return
    if (!bot.entity) return
    if (Date.now() > st.deadline) return finishAttack('timeout')
    const target = bot.nearestEntity(e => e !== bot.entity && e.isValid !== false &&
      (name === '*' || e.name === name || e.username === name || e.displayName === name) &&
      e.position.distanceTo(bot.entity.position) <= st.radius)
    if (!target) {
      if (st.targetId !== null) return finishAttack('target_gone')
      emit('attack_waiting', { target: name })
      return
    }
    if (st.targetId === null) {
      st.targetId = target.id
      emit('attack_target', { id: target.id, name: target.name, username: target.username, displayName: target.displayName, pos: target.position, distance: target.position.distanceTo(bot.entity.position) })
    }
    const height = target.height || 1.8
    bot.lookAt(target.position.offset(0, height * 0.75, 0), true).catch(() => {})
    try {
      bot.attack(target)
      st.swings++
      emit('attack_swing', { targetId: target.id, swings: st.swings, distance: Number(target.position.distanceTo(bot.entity.position).toFixed(2)) })
    } catch (e) {
      emit('attack_error', { message: e.message })
    }
  }, 600)
}

// ---- status ----------------------------------------------------------------
function emitStatus () {
  if (!bot.entity) return emit('status', { spawned: false })
  const nearby = Object.values(bot.entities)
    .filter(e => e !== bot.entity)
    .map(e => ({ id: e.id, name: e.name, username: e.username, entityType: e.type, dist: e.position.distanceTo(bot.entity.position), pos: e.position }))
    .sort((a, b) => a.dist - b.dist)
    .slice(0, 10)
  emit('status', {
    spawned: true,
    username: bot.username,
    position: bot.entity.position,
    health: bot.health,
    food: bot.food,
    gameMode: bot.game && bot.game.gameMode,
    heldItem: bot.heldItem && bot.heldItem.name,
    nearby
  })
}

// ---- stdin control ---------------------------------------------------------
const rl = readline.createInterface({ input: process.stdin, terminal: false })
rl.on('line', (line) => {
  const text = line.trim()
  if (!text) return
  if (text.startsWith('chat ')) {
    sendChat(text.slice('chat '.length), 'stdin')
  } else if (text.startsWith('attack')) {
    const parts = text.split(/\s+/)
    const name = parts[1] || 'zombie'
    const ms = Number(parts[2]) || 15000
    attackNearest(name, ms, 8)
  } else if (text === 'status') {
    emitStatus()
  } else if (text === 'attack-stop') {
    finishAttack('manual_stop')
  } else if (text === 'quit' || text === 'stop') {
    finish(0)
  } else if (text === 'help') {
    emit('help', { text: 'chat <message> | attack <name> [ms] | attack-stop | status | quit' })
  } else {
    emit('unknown_command', { text })
  }
})

// ---- hard timeout ----------------------------------------------------------
setTimeout(() => {
  emit('timeout', { timeoutSec: cfg.timeout })
  finish(0)
}, cfg.timeout * 1000)

// Give stdin pipe owners a hint that we are up as soon as the process starts.
emit('process_started', { pid: process.pid, node: process.version })
