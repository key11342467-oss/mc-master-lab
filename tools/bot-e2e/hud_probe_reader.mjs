#!/usr/bin/env node
// M0-5 sidebar HUD probe reader (mineflayer, Java 1.20.1).
// Connects, snapshots bot.scoreboard.sidebar at spawn and after scoreboard packets,
// prints JSONL to stdout (and optionally --log), quits after --hold-ms.
//
// Usage: node hud_probe_reader.mjs --host 127.0.0.1 --port 25567 --username HudProbe \
//          --hold-ms 6000 --log ..\..\.tools\hud-probe\client.jsonl
import fs from 'node:fs'
import path from 'node:path'
import mineflayer from 'mineflayer'

function parseArgs (argv) {
  const cfg = { host: '127.0.0.1', port: 25567, username: 'HudProbe', version: '1.20.1', holdMs: 6000, log: null, timeoutSec: 25 }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    const next = () => {
      if (i + 1 >= argv.length) { console.error(`missing value for ${a}`); process.exit(2) }
      return argv[++i]
    }
    switch (a) {
      case '--host': cfg.host = next(); break
      case '--port': cfg.port = Number(next()); break
      case '--username': cfg.username = next(); break
      case '--version': cfg.version = next(); break
      case '--hold-ms': cfg.holdMs = Number(next()); break
      case '--timeout': cfg.timeoutSec = Number(next()); break
      case '--log': cfg.log = next(); break
      default: console.error(`unknown argument: ${a}`); process.exit(2)
    }
  }
  if (![cfg.port, cfg.holdMs, cfg.timeoutSec].every(Number.isFinite)) { console.error('port/hold-ms/timeout must be numbers'); process.exit(2) }
  return cfg
}

const cfg = parseArgs(process.argv.slice(2))
if (cfg.log) fs.mkdirSync(path.dirname(path.resolve(cfg.log)), { recursive: true })
let exiting = false

function emit (obj) {
  const line = JSON.stringify({ t: new Date().toISOString(), ...obj })
  if (cfg.log) fs.appendFileSync(cfg.log, line + '\n')
  process.stdout.write(line + '\n')
}

const bot = mineflayer.createBot({
  host: cfg.host, port: cfg.port, username: cfg.username, version: cfg.version,
  auth: 'offline', hideErrors: false
})

function snapshot (tag) {
  const sb = bot.scoreboard && bot.scoreboard.sidebar
  const out = { type: 'sidebar', tag, exists: !!sb }
  if (sb) {
    out.objective = sb.name
    out.title = sb.title ? sb.title.toString() : null
    out.titleMotd = sb.title && sb.title.toMotd ? sb.title.toMotd() : null
    out.items = sb.items.map(it => ({
      name: it.name,
      value: it.value,
      display: it.displayName ? it.displayName.toString() : null
    }))
  }
  emit(out)
}

function finish (code) {
  if (exiting) return
  exiting = true
  emit({ type: 'shutdown', code })
  try { bot.quit('hud probe done') } catch {}
  setTimeout(() => process.exit(code), 400)
}

bot.once('spawn', () => {
  emit({ type: 'spawn', username: bot.username, version: bot.version })
  setTimeout(() => snapshot('initial'), 1200)
  setTimeout(() => snapshot('hold_end'), cfg.holdMs)
  setTimeout(() => finish(0), cfg.holdMs + 700)
})

bot.on('scoreboardCreated', sb => { emit({ type: 'objective_created', objective: sb.name }); snapshot('after_created') })
bot.on('scoreboardTitleChanged', sb => { emit({ type: 'title_changed', objective: sb.name, title: sb.title ? sb.title.toString() : null }); snapshot('after_title') })
bot.on('scoreboardPosition', (pos, sb) => { emit({ type: 'position', position: pos, objective: sb && sb.name }); snapshot('after_position') })
bot.on('scoreUpdated', (sb, item) => { emit({ type: 'score_updated', objective: sb.name, name: item.name, value: item.value }); snapshot('after_score') })
bot.on('scoreboardDeleted', sb => emit({ type: 'objective_deleted', objective: sb && sb.name }))
bot.on('scoreRemoved', (sb, item) => emit({ type: 'score_removed', objective: sb.name, name: item && item.name }))
bot.on('error', err => emit({ type: 'error', message: err && err.message }))
bot.on('end', reason => { emit({ type: 'end', reason: String(reason) }); finish(0) })

setTimeout(() => { emit({ type: 'timeout' }); finish(1) }, cfg.timeoutSec * 1000)
