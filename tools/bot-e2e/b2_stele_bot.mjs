#!/usr/bin/env node
// B2 营地碑林实机 e2e 配套：最小 mineflayer 客户端。
// stdout 每行一个 JSON 事件；stdin 每行一条指令：
//   chat <文本>   以玩家身份发一条聊天/命令（如 /trigger ab_read set 1）
//   quit          断开连接（保留进程；用于静默刻碑测试）
//   join          重新连接（先 quit 再建新 bot）
//   exit          断开并退出进程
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
  username: opt('--username', 'SteleB2Bot'),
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
