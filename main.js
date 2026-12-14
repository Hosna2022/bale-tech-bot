/**
 * Bale Tech Support Bot — Telerun (Node / main.js)
 * Env: BALE_BOT_TOKEN, OFM_BASE_URL, OFM_API_KEY, OFM_MODEL, ...
 */

const fs = require("fs");
const path = require("path");

const BALE_TOKEN = (process.env.BALE_BOT_TOKEN || "").trim();
const OFM_BASE_URL = (process.env.OFM_BASE_URL || "https://api.deepseek.com").replace(/\/$/, "");
const OFM_API_KEY = (process.env.OFM_API_KEY || "").trim();
const OFM_MODEL = (process.env.OFM_MODEL || "deepseek-chat").trim();
const DAILY_LIMIT = Number(process.env.DAILY_CREDIT_LIMIT || 30);
const MAX_TOKENS = Number(process.env.MAX_TOKENS_PER_REPLY || 800);
const SPECIALIST_ID = (process.env.SPECIALIST_BALE_ID || "").trim();
const SPECIALIST_USER = (process.env.SPECIALIST_USERNAME || "").trim();

const DATA_DIR = (() => {
  const pref = process.env.DATA_DIR || "persistent";
  if (fs.existsSync(pref)) return pref;
  const fallback = "data";
  fs.mkdirSync(fallback, { recursive: true });
  return fallback;
})();
fs.mkdirSync(DATA_DIR, { recursive: true });

const OFFSET_FILE = path.join(DATA_DIR, "offset.json");
const CREDITS_FILE = path.join(DATA_DIR, "credits.json");
const BALE_API = `https://tapi.bale.ai/bot${BALE_TOKEN}`;

const SYSTEM_PROMPT = `تو یک دستیار فنی متخصص در شبکه‌های ارتباطی و رایانه هستی.
حوزه‌ها: TCP/IP، مسیریابی، سوییچینگ، وای‌فای، سرور لینوکس/ویندوز، عیب‌یابی شبکه، DNS، DHCP، فایروال، کابل‌کشی، تجهیزات سیسکو/میکروتیک/یوبی‌کویتی و مشکلات رایج دسکتاپ.

قوانین پاسخ:
- فارسی روان و دقیق جواب بده.
- مرحله‌به‌مرحله و عملی راهنمایی کن.
- اگر اطلاعات کافی نیست، سوال شفاف بپرس.
- از حدس بی‌اساس پرهیز کن.
- اگر مشکل پیچیده بود، کاربر را به متخصص ارجاع بده.
- پاسخ را مختصر و کاربردی نگه دار.`;

function log(...args) {
  console.log(...args);
}

function loadJson(file, def) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    return def;
  }
}

function saveJson(file, obj) {
  fs.writeFileSync(file, JSON.stringify(obj));
}

function loadOffset() {
  return Number(loadJson(OFFSET_FILE, { offset: 0 }).offset || 0);
}

function saveOffset(offset) {
  saveJson(OFFSET_FILE, { offset });
}

function dayKey() {
  return new Date().toISOString().slice(0, 10);
}

function getRemaining(userId) {
  const data = loadJson(CREDITS_FILE, {});
  const used = Number((data[dayKey()] || {})[String(userId)] || 0);
  return Math.max(0, DAILY_LIMIT - used);
}

function consume(userId) {
  const data = loadJson(CREDITS_FILE, {});
  const day = dayKey();
  data[day] = data[day] || {};
  const uid = String(userId);
  const used = Number(data[day][uid] || 0);
  if (used >= DAILY_LIMIT) return false;
  data[day][uid] = used + 1;
  for (const k of Object.keys(data)) {
    if (k !== day) delete data[k];
  }
  saveJson(CREDITS_FILE, data);
  return true;
}

function referralSuffix() {
  if (SPECIALIST_USER) return `\n\n───\nبرای بررسی عمیق‌تر: @${SPECIALIST_USER}`;
  if (SPECIALIST_ID) return "\n\n───\nبرای بررسی عمیق‌تر با پشتیبانی تخصصی هماهنگ می‌شود.";
  return "";
}

async function baleCall(method, body = null, timeoutMs = 60000) {
  const url = `${BALE_API}/${method}`;
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const opts = { method: body ? "POST" : "GET", headers: {}, signal: ctrl.signal };
    if (body) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    const data = await res.json();
    if (!data.ok) throw new Error(data.description || JSON.stringify(data));
    return data.result;
  } finally {
    clearTimeout(t);
  }
}

async function sendMessage(chatId, text) {
  return baleCall("sendMessage", { chat_id: chatId, text: String(text).slice(0, 4000) });
}

async function sendTyping(chatId) {
  try {
    await baleCall("sendChatAction", { chat_id: chatId, action: "typing" }, 10000);
  } catch {}
}

async function chatLlm(userText) {
  const res = await fetch(`${OFM_BASE_URL}/chat/completions`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${OFM_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model: OFM_MODEL,
      messages: [
        { role: "system", content: SYSTEM_PROMPT },
        { role: "user", content: userText },
      ],
      max_tokens: MAX_TOKENS,
      temperature: 0.4,
    }),
  });
  if (!res.ok) {
    const t = await res.text();
    throw new Error(`LLM ${res.status}: ${t.slice(0, 300)}`);
  }
  const data = await res.json();
  return (data.choices?.[0]?.message?.content || "").trim();
}

async function handleMessage(msg) {
  const chatId = msg.chat.id;
  const userId = msg.from?.id || chatId;
  const text = (msg.text || msg.caption || "").trim();

  if (!text) {
    await sendMessage(chatId, "لطفاً سوال فنی را به صورت متن ارسال کنید.");
    return;
  }

  if (text === "/start" || text === "/help") {
    await sendMessage(
      chatId,
      `سلام 👋\nمن دستیار فنی شبکه و کامپیوتر هستم.\n\n` +
        `• سوالات شبکه، سرور، وای‌فای، لینوکس و عیب‌یابی را بپرسید\n` +
        `• اعتبار روزانه: ${DAILY_LIMIT} پرسش\n` +
        `• باقیمانده امروز شما: ${getRemaining(userId)}\n\n` +
        `برای شروع فقط سوالتان را بنویسید.`
    );
    return;
  }

  if (text === "/credit" || text === "/اعتبار") {
    await sendMessage(chatId, `اعتبار باقیمانده امروز: ${getRemaining(userId)} از ${DAILY_LIMIT}`);
    return;
  }

  if (!consume(userId)) {
    await sendMessage(
      chatId,
      `اعتبار روزانه تمام شده (${DAILY_LIMIT} پرسش).\nفردا دوباره می‌توانید استفاده کنید.` + referralSuffix()
    );
    return;
  }

  await sendTyping(chatId);
  try {
    const answer = (await chatLlm(text)) || "پاسخی دریافت نشد. دوباره تلاش کنید.";
    await sendMessage(chatId, answer + referralSuffix());
  } catch (e) {
    log("Reply error:", e.message);
    try {
      await sendMessage(chatId, "خطا در پردازش. لطفاً کمی بعد دوباره بپرسید.");
    } catch {}
  }
}

async function main() {
  log("=== Bale Tech Bot (Telerun / main.js) ===");
  if (!BALE_TOKEN) {
    log("ERROR: BALE_BOT_TOKEN تنظیم نشده");
    process.exit(1);
  }
  if (!OFM_API_KEY) {
    log("ERROR: OFM_API_KEY تنظیم نشده");
    process.exit(1);
  }

  const me = await baleCall("getMe", null, 20000);
  log(`Bot online: @${me.username} id=${me.id}`);
  log(`Model: ${OFM_BASE_URL} / ${OFM_MODEL}`);
  log(`Data dir: ${path.resolve(DATA_DIR)}`);

  let offset = loadOffset();
  log("Polling... offset =", offset);

  while (true) {
    try {
      const updates = await baleCall(
        "getUpdates",
        { offset, timeout: 25, allowed_updates: ["message"] },
        40000
      );
      for (const u of updates || []) {
        const next = u.update_id + 1;
        if (next > offset) {
          offset = next;
          saveOffset(offset);
        }
        if (!u.message) continue;
        log(`[msg] chat=${u.message.chat.id} text=${(u.message.text || "").slice(0, 60)}`);
        try {
          await handleMessage(u.message);
          log("[done]");
        } catch (e) {
          log("[fail]", e.message);
        }
      }
    } catch (e) {
      log("Poll error:", e.message);
      await new Promise((r) => setTimeout(r, 3000));
    }
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
