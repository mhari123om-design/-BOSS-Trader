/* BOSS TRADER — web demo (paper trading simulator)
   Mirrors the desktop app logic: fixed amount, momentum pick among
   affordable stocks, target / stop-loss / time exit, daily limits.
   This is a SIMULATION. No real orders. No profit guarantee. */

const STOCKS = [
  { name: "SUZLON", price: 65 },
  { name: "IDEA", price: 14 },
  { name: "YESBANK", price: 21 },
  { name: "TRIDENT", price: 35 },
  { name: "IDFCFIRSTB", price: 72 },
  { name: "NHPC", price: 85 },
  { name: "RELIANCE", price: 2900 },
  { name: "TCS", price: 3900 },
];

const MAX_DAILY_LOSS = 50;
const MAX_DAILY_PROFIT = 30;
const HOLD_SECONDS = 20; // demo speed

/* 🔗 Apna LinkedIn profile URL yahan daalo (ek jagah change = sab jagah) */
const LINKEDIN_PROFILE = "https://www.linkedin.com/in/mr-hariom-mishra-51a9332a8/";
const PROJECT_URL = "https://github.com/mhari123om-design/-BOSS-Trader";

const state = {
  prices: {},
  history: {},
  prev: {},
  running: false,
  position: null,
  balance: 5000,
  dayPnl: 0,
  trades: 0,
  wins: 0,
  equity: [5000],
  log: [],
};

const $ = (id) => document.getElementById(id);
const money = (n) => "₹" + Number(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const pct = (n) => (n >= 0 ? "+" : "") + n.toFixed(3) + "%";
const now = () => new Date().toLocaleTimeString("en-GB");

/* ---------- init ---------- */
function init() {
  STOCKS.forEach((s) => {
    state.prices[s.name] = s.price;
    state.prev[s.name] = s.price;
    state.history[s.name] = Array.from({ length: 24 }, () => s.price);
  });
  loadSaved();
  renderWatch();
  drawEquity();
  log("BOSS Trader web demo ready. Mode: PAPER. This is a simulation.", "ok");
  log("Tip: press Start Auto and watch the cycle buy → hold → sell.", "muted");
}

function loadSaved() {
  try {
    const saved = JSON.parse(localStorage.getItem("bossTraderDemo") || "null");
    if (saved) {
      state.balance = saved.balance ?? state.balance;
      state.dayPnl = saved.dayPnl ?? 0;
      state.trades = saved.trades ?? 0;
      state.wins = saved.wins ?? 0;
    }
  } catch (e) { /* ignore */ }
}

function save() {
  try {
    localStorage.setItem("bossTraderDemo", JSON.stringify({
      balance: state.balance, dayPnl: state.dayPnl,
      trades: state.trades, wins: state.wins,
    }));
  } catch (e) { /* ignore */ }
}

/* ---------- market tick ---------- */
function tick() {
  STOCKS.forEach((s) => {
    const p = state.prices[s.name];
    const drift = (Math.random() - 0.5) * 0.006; // ±0.3%
    state.prev[s.name] = p;
    state.prices[s.name] = Math.max(1, +(p * (1 + drift)).toFixed(2));
    const h = state.history[s.name];
    h.push(state.prices[s.name]);
    if (h.length > 24) h.shift();
  });

  renderWatch();
  monitorPosition();
  drawEquity();
  renderHero();
}

function momentum(name) {
  const p = state.prices[name];
  const pr = state.prev[name] || p;
  return pr ? ((p - pr) / pr) * 100 : 0;
}

function affordable(name, amount) {
  return state.prices[name] <= amount;
}

function pickSymbol() {
  const amount = +($("amount").value || 100);
  const list = STOCKS.filter((s) => affordable(s.name, amount));
  const pool = list.length ? list : STOCKS;
  let best = pool[0].name, bestScore = -Infinity;
  pool.forEach((s) => {
    const m = momentum(s.name);
    if (m > bestScore) { bestScore = m; best = s.name; }
  });
  return best;
}

/* ---------- trading cycle ---------- */
function autoStep() {
  if (!state.running) return;

  if (state.dayPnl <= -MAX_DAILY_LOSS) { log("Daily max loss reached. Auto-stop.", "err"); stopAuto(); return; }
  if (state.dayPnl >= MAX_DAILY_PROFIT) { log("Daily profit target reached. Auto-stop.", "ok"); stopAuto(); return; }

  if (!state.position) {
    const amount = +($("amount").value || 100);
    const name = pickSymbol();
    const price = state.prices[name];
    const qty = Math.floor(amount / price);

    if (qty < 1) {
      log(`₹${amount} too small for ${name} @ ₹${price.toFixed(2)}. Add cheaper stocks.`, "warn");
      return;
    }

    state.position = { name, qty, entry: price, time: Date.now() };
    state.trades++;
    state.balance -= qty * price;
    log(`BUY ${name} x${qty} @ ₹${price.toFixed(2)} (₹${(qty * price).toFixed(2)})`, "ok");
    renderStats();
  }
}

function monitorPosition() {
  if (!state.position) return;
  const pos = state.position;
  const price = state.prices[pos.name];
  const change = ((price - pos.entry) / pos.entry) * 100;
  const target = +($("target").value || 0.8);
  const sl = +($("sl").value || 0.4);
  const held = (Date.now() - pos.time) / 1000;

  let reason = null;
  if (change >= target) reason = `Target hit (${pct(change)})`;
  else if (change <= -sl) reason = `Stop loss (${pct(change)})`;
  else if (held > HOLD_SECONDS) reason = `Time exit (${pct(change)}, ${HOLD_SECONDS}s)`;

  if (reason) {
    const pnl = (price - pos.entry) * pos.qty;
    state.balance += pos.qty * price;
    state.dayPnl += pnl;
    if (pnl >= 0) state.wins++;
    log(`SELL ${pos.name} x${pos.qty} @ ₹${price.toFixed(2)} → ${reason}. P/L ₹${pnl.toFixed(2)}`, pnl >= 0 ? "ok" : "err");
    state.position = null;
    state.equity.push(state.balance);
    if (state.equity.length > 120) state.equity.shift();
    save();
    renderStats();
  }
}

/* ---------- UI ---------- */
function renderWatch() {
  const tbody = $("watchBody");
  const amount = +($("amount").value || 100);
  const pick = state.running ? pickSymbol() : null;
  tbody.innerHTML = "";

  STOCKS.forEach((s) => {
    const p = state.prices[s.name];
    const m = momentum(s.name);
    const tr = document.createElement("tr");
    if (pick === s.name) tr.className = "picked";
    const sig = pick === s.name
      ? `<span class="sig">● SELECTED</span>`
      : affordable(s.name, amount)
        ? `<span class="sig none">—</span>`
        : `<span class="sig none">too costly</span>`;
    tr.innerHTML = `
      <td>${s.name}</td>
      <td>₹${p.toFixed(2)}</td>
      <td class="${m >= 0 ? "up" : "down"}">${pct(m)}</td>
      <td class="spark-cell"><canvas width="70" height="22"></canvas></td>
      <td>${sig}</td>`;
    tbody.appendChild(tr);
    drawSpark(tr.querySelector("canvas"), state.history[s.name], m >= 0);
  });
}

function drawSpark(canvas, data, up) {
  const ctx = canvas.getContext("2d");
  const w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  const min = Math.min(...data), max = Math.max(...data);
  const range = max - min || 1;
  ctx.beginPath();
  data.forEach((v, i) => {
    const x = (i / (data.length - 1)) * (w - 2) + 1;
    const y = h - 2 - ((v - min) / range) * (h - 4);
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  });
  ctx.strokeStyle = up ? "#22c55e" : "#ef4444";
  ctx.lineWidth = 1.6;
  ctx.stroke();
}

function drawEquity() {
  const canvas = $("equityChart");
  const ctx = canvas.getContext("2d");
  const w = canvas.width, h = canvas.height;
  const data = state.equity.length > 1 ? state.equity : [5000, 5000];
  const min = Math.min(...data) - 5, max = Math.max(...data) + 5;
  const range = max - min || 1;

  ctx.clearRect(0, 0, w, h);

  // grid
  ctx.strokeStyle = "rgba(34,197,94,0.10)";
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = (i / 4) * h;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }

  const pts = data.map((v, i) => ({
    x: (i / (data.length - 1)) * w,
    y: h - ((v - min) / range) * h,
  }));

  // area fill
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, "rgba(255,212,0,0.28)");
  grad.addColorStop(1, "rgba(34,197,94,0.02)");
  ctx.beginPath();
  ctx.moveTo(pts[0].x, h);
  pts.forEach((p) => ctx.lineTo(p.x, p.y));
  ctx.lineTo(pts[pts.length - 1].x, h);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  // line
  ctx.beginPath();
  pts.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
  ctx.strokeStyle = "#22c55e";
  ctx.lineWidth = 2.4;
  ctx.stroke();

  // last dot
  const last = pts[pts.length - 1];
  ctx.beginPath();
  ctx.arc(last.x, last.y, 4, 0, Math.PI * 2);
  ctx.fillStyle = "#ffd400";
  ctx.fill();
}

function renderStats() {
  $("dayPnl").textContent = money(state.dayPnl);
  $("dayPnl").className = state.dayPnl >= 0 ? "up" : "down";
  $("trades").textContent = state.trades;
  $("winRate").textContent = state.trades ? Math.round((state.wins / state.trades) * 100) + "%" : "—";
  $("position").textContent = state.position
    ? `${state.position.name} x${state.position.qty}`
    : "None";
  renderHero();
}

function renderHero() {
  $("heroBalance").textContent = money(state.balance + (state.position ? state.position.qty * state.prices[state.position.name] : 0));
  $("heroPnl").textContent = money(state.dayPnl);
  $("heroPnl").className = state.dayPnl >= 0 ? "up" : "down";
  $("heroTrades").textContent = state.trades;
}

function log(msg, type = "") {
  const box = $("log");
  const line = document.createElement("div");
  line.className = type;
  line.textContent = `[${now()}] ${msg}`;
  box.appendChild(line);
  if (box.children.length > 200) box.removeChild(box.firstChild);
  box.scrollTop = box.scrollHeight;
}

/* ---------- controls ---------- */
function startAuto() {
  state.running = true;
  $("startBtn").disabled = true;
  $("stopBtn").disabled = false;
  $("statusChip").textContent = "RUNNING";
  $("statusChip").className = "chip running";
  log("Auto trader started (PAPER SIMULATION).", "ok");
  tick();
}

function stopAuto() {
  state.running = false;
  $("startBtn").disabled = false;
  $("stopBtn").disabled = true;
  $("statusChip").textContent = "IDLE";
  $("statusChip").className = "chip";
  log("Auto trader stopped.", "warn");
  if (state.position) {
    const pos = state.position;
    const price = state.prices[pos.name];
    const pnl = (price - pos.entry) * pos.qty;
    state.balance += pos.qty * price;
    state.dayPnl += pnl;
    log(`Position closed on stop: ${pos.name} P/L ₹${pnl.toFixed(2)}`, pnl >= 0 ? "ok" : "err");
    state.position = null;
    renderStats();
  }
}

function resetDemo() {
  state.running = false;
  state.position = null;
  state.balance = 5000;
  state.dayPnl = 0;
  state.trades = 0;
  state.wins = 0;
  state.equity = [5000];
  $("startBtn").disabled = false;
  $("stopBtn").disabled = true;
  $("statusChip").textContent = "IDLE";
  $("statusChip").className = "chip";
  $("log").innerHTML = "";
  save();
  renderStats();
  drawEquity();
  log("Demo reset. Balance ₹5,000.00", "ok");
}

/* ---------- wiring ---------- */
document.addEventListener("DOMContentLoaded", () => {
  init();
  renderStats();

  $("startBtn").addEventListener("click", startAuto);
  $("stopBtn").addEventListener("click", stopAuto);
  $("resetBtn").addEventListener("click", resetDemo);
  $("clearLog").addEventListener("click", () => ($("log").innerHTML = ""));
  $("refreshBtn").addEventListener("click", () => { tick(); log("Prices refreshed.", "muted"); });

  // LinkedIn: profile link + one-click share
  const liProfile = $("liProfile");
  if (liProfile) liProfile.href = LINKEDIN_PROFILE;
  const shareBtn = $("shareLinkedIn");
  if (shareBtn) {
    shareBtn.addEventListener("click", () => {
      const page = location.protocol.startsWith("http") ? location.href : PROJECT_URL;
      const url = "https://www.linkedin.com/sharing/share-offsite/?url=" + encodeURIComponent(page);
      window.open(url, "linkedin-share", "width=680,height=700,noopener");
      log("LinkedIn share window opened.", "muted");
    });
  }

  setInterval(() => {
    tick();
    if (state.running) autoStep();
  }, 1500);
});
