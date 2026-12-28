#!/usr/bin/env node
// B4 动词层实机 e2e 配套：最小 mineflayer 客户端（基于 b2_stele_bot.mjs）。
// stdout 每行一个 JSON 事件；stdin 每行一条指令：
//   chat <文本>      以玩家身份发一条聊天/命令（如 /trigger ab_verb set 1）
//   use <实体名> <mouse>  对最近的同名实体发 use_entity 包（mouse=0 交互 / 1 攻击 / 2 交互+命中点）
//   entities         列出当前已追踪实体（调试）
//   quit / join      断开（保留进程）/ 重新连接
//   exit             断开并退出进程
// 另需全局 node_modules（tools/bot-e2e/node_modules，主树已装 mineflayer）。
import process from 'node:process';
import readline from 'node:readline';
import mineflayer from 'mineflayer';

const argv = process.argv.slice(2);
function opt(name, def) {
  const i = argv.indexOf(name);
  return i >= 0 && i + 1 < argv.length ? argv[i + 1] : def;
}
const cfg = {
  host: opt('--host', '127.0.0.1'),
  port: Number(opt('--port', '25567')),
  username: opt('--username', 'VerbB4Bot'),
  version: opt('--version', '1.20.1'),
};

let bot = null;
let connected = false;
let generation = 0;

function emit(ev, extra = {}) {
  process.stdout.write(JSON.stringify({ t: new Date().toISOString(), ev, ...extra }) + '\n');
}
function posOf() {
  const p = bot?.entity?.position;
  return p ? { x: +p.x.toFixed(3), y: +p.y.toFixed(3), z: +p.z.toFixed(3) } : null;
}
function attach(b, gen) {
  b.on('login', () => emit('login', { gen, username: cfg.username }));
  b.on('spawn', () => {
    if (gen === generation) connected = true;
    emit('spawn', { gen, pos: posOf(), health: b.health ?? null });
  });
  b.on('message', (jsonMsg, position) => {
    let text = '';
    try { text = jsonMsg?.toString?.() ?? String(jsonMsg ?? ''); } catch { /* ignore */ }
    emit('message', { gen, text, position: position ?? null });
  });
  b.on('chat', (username, message) => emit('chat', { gen, username, message }));
  b.on('title', (text, kind) => emit('title', { gen, text: String(text ?? ''), kind: kind ?? null }));
  b.on('actionBar', (text) => emit('actionbar', { gen, text: String(text ?? '') }));
  b.on('death', () => emit('death', { gen, pos: posOf() }));
  b.on('kicked', (reason) => emit('kicked', { gen, reason: String(reason) }));
  b.on('error', (e) => emit('error', { gen, error: String(e?.message || e) }));
  b.on('end', (reason) => {
    if (gen === generation) connected = false;
    emit('end', { gen, reason: String(reason ?? '') });
  });
  // 调试：实体生成/销毁只记名字与 id，不刷屏（B4 需要确认 interaction 实体已被客户端追踪）
  b.on('entitySpawn', (entity) => {
    const n = entity?.name;
    if (n === 'interaction' || n === 'text_display') {
      const p = entity.position;
      emit('entity', { gen, name: n, id: entity.id, pos: p ? { x: +p.x.toFixed(2), y: +p.y.toFixed(2), z: +p.z.toFixed(2) } : null });
    }
  });
}
function join() {
  const gen = ++generation;
  connected = false;
  try {
    bot = mineflayer.createBot({
      host: cfg.host, port: cfg.port, username: cfg.username, version: cfg.version,
      auth: 'offline', hideErrors: false,
    });
  } catch (e) {
    emit('fatal', { error: String(e?.message || e) });
    return;
  }
  attach(bot, gen);
  emit('joining', { gen });
}

join();

const rl = readline.createInterface({ input: process.stdin });
rl.on('line', (line) => {
  const s = line.trim();
  if (!s) return;
  if (s === 'join') {
    try { bot?.quit?.(); } catch { /* ignore */ }
    setTimeout(join, 600);
    return;
  }
  if (s === 'quit') {
    emit('quit_sent');
    try { bot?.quit?.(); } catch (e) { emit('error', { error: String(e?.message || e) }); }
    return;
  }
  if (s === 'exit') {
    try { bot?.quit?.(); } catch { /* ignore */ }
    setTimeout(() => process.exit(0), 400);
    return;
  }
  if (s === 'entities') {
    const list = Object.values(bot?.entities || {})
      .filter((e) => e && e.name && e.name !== 'player')
      .map((e) => ({ name: e.name, id: e.id, pos: e.position ? { x: +e.position.x.toFixed(2), y: +e.position.y.toFixed(2), z: +e.position.z.toFixed(2) } : null }));
    emit('entities', { gen: generation, list });
    return;
  }
  if (s.startsWith('use ')) {
    const parts = s.split(/\s+/);
    const name = (parts[1] || '').toLowerCase();
    const mouse = parts[2] === undefined ? 0 : Number(parts[2]);
    const ents = Object.values(bot?.entities || {}).filter((e) => e && e.name === name);
    if (!ents.length) {
      emit('use', { ok: false, error: 'entity_not_found', name, mouse, known: Object.values(bot?.entities || {}).filter((e) => e && e.name).map((e) => e.name) });
      return;
    }
    // 取离玩家最近的一个
    const me = bot?.entity?.position;
    ents.sort((a, b) => {
      const da = me ? a.position.distanceTo(me) : 0;
      const db = me ? b.position.distanceTo(me) : 0;
      return da - db;
    });
    const ent = ents[0];
    const p = ent.position;
    // 1.20.1 use_entity：{target, mouse, x,y,z(仅 mouse=2), hand(0|2), sneaking}；命中点相对实体位置：
    // 箱子中心偏前（x=0, y=1.0, z=0.5 → 世界 1907.5, 253, 2084.0），在 interaction 箱体内。
    const payload = mouse === 2
      ? { target: ent.id, mouse: 2, x: 0, y: 1.0, z: 0.5, hand: 0, sneaking: false }
      : { target: ent.id, mouse, hand: 0, sneaking: false };
    try {
      bot._client.write('use_entity', payload);
      emit('use', { ok: true, name, mouse, id: ent.id, pos: p ? { x: p.x, y: p.y, z: p.z } : null, botPos: posOf(), payload });
    } catch (e) {
      emit('use', { ok: false, error: String(e?.message || e) });
    }
    return;
  }
  if (s.startsWith('chat ')) {
    const msg = s.slice(5);
    if (!connected || !bot) {
      emit('chat_failed', { msg, error: 'not connected' });
      return;
    }
    try {
      bot.chat(msg);
      emit('chat_sent', { msg });
    } catch (e) {
      emit('chat_failed', { msg, error: String(e?.message || e) });
    }
    return;
  }
  emit('unknown_command', { line: s });
});
process.on('SIGTERM', () => {
  try { bot?.quit?.(); } catch { /* ignore */ }
  process.exit(0);
});
