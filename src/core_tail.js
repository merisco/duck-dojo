let FM;
try { FM = FileManager.iCloud(); FM.documentsDirectory(); } catch (e) { FM = FileManager.local(); }
const DIR = FM.joinPath(FM.documentsDirectory(), "duck-dojo");
if (!FM.fileExists(DIR)) FM.createDirectory(DIR, true);
const FILE = FM.joinPath(DIR, "state.json");

async function load() {
  try {
    if (!FM.fileExists(FILE)) return null;
    if (FM.isFileStoredIniCloud(FILE) && !FM.isFileDownloaded(FILE)) await FM.downloadFileFromiCloud(FILE);
    return JSON.parse(FM.readString(FILE));
  } catch (e) { return null; }
}
function store(s) { try { if (s && s.days) FM.writeString(FILE, JSON.stringify(s)); } catch (e) {} }

const pad = n => String(n).padStart(2, "0");
const ds = (d = new Date()) => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
const shift = (s, n) => { const [y, m, d] = s.split("-").map(Number); return ds(new Date(y, m - 1, d + n)); };
function streak(s) {
  if (!s || !s.days) return 0;
  let d = ds(), n = 0;
  if (!s.days[d]) d = shift(d, -1);
  while (s.days[d] || (s.frozen && s.frozen[d])) { if (s.days[d]) n++; d = shift(d, -1); }
  return n;
}

// 每日提醒：提醒時間通知一次；remindAt 在 21:00 以前、且沒關掉 remind2 時，2 小時後還沒上課再補一次（語氣比較急）
function remindTimes(s) {
  const h = s && typeof s.remindAt === "number" ? s.remindAt : 21;
  if (h < 0) return [];
  const h2 = s && s.remind2 === false ? -1 : h + 2 <= 23 ? h + 2 : -1;
  return h2 < 0 ? [h] : [h, h2];
}
async function schedule(s) {
  const ids = [0, 1, 2, 3, 4, 5, 6, 7].map(i => "duck-" + i), ids2 = ids.map(x => x.replace("duck-", "duck-r"));
  try { await Notification.removePending(ids.concat(ids2)); } catch (e) {}
  const hs = remindTimes(s);
  if (!hs.length) return;
  const now = new Date(), st = streak(s);
  for (let i = 0; i < 8; i++) {
    for (let k = 0; k < hs.length; k++) {
      const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() + i, hs[k], 0, 0);
      if (d <= now) continue;
      if (i === 0 && s && s.days && s.days[ds(d)]) continue;
      const n = new Notification();
      n.identifier = (k ? ids2 : ids)[i];
      n.title = "小鴨刷題";
      if (k === 0) n.body = i === 0 && st > 0 ? "連續 " + st + " 天了，今天的 3 分鐘還沒做！" : i === 0 ? "今天的 3 分鐘小課在等你 🦆" : "今天也來一堂 3 分鐘的小課吧 🦆";
      else {
        const left = 24 - hs[k], soon = left <= 3 ? "今天只剩 " + left + " 小時了！" : "剛剛的提醒還沒處理喔！";
        n.body = i === 0 && st > 0 ? "🔥 連續 " + st + " 天快斷了！" + soon + "現在花 3 分鐘保住它" : "⏰ " + soon + "今天還沒上課，3 分鐘就好，快來！";
      }
      n.openURL = URLScheme.forRunningScript();
      n.setTriggerDate(d);
      try { await n.schedule(); } catch (e) {}
    }
  }
}

const Y = new Color("#ffc21a"), INK = new Color("#1b1c22"), OR = new Color("#ff8a1f");
function nextMidnight() { const d = new Date(); d.setHours(24, 0, 30, 0); return d; }

function buildWidget(s) {
  const fam = config.widgetFamily || "small";
  const st = streak(s), done = !!(s && s.days && s.days[ds()]);
  const w = new ListWidget();
  w.url = URLScheme.forRunningScript();
  w.refreshAfterDate = new Date(Math.min(nextMidnight().getTime(), Date.now() + 60 * 60 * 1000));
  const flame = SFSymbol.named("flame.fill");

  if (fam === "accessoryInline") {
    w.addText((done ? "✓ " : "") + "🔥 " + st + " 天" + (done ? "" : "・今天還沒刷"));
    return w;
  }
  if (fam === "accessoryCircular") {
    w.addAccessoryWidgetBackground = true;
    const sy = w.addImage(flame.image); sy.imageSize = new Size(16, 16); sy.centerAlignImage();
    const t = w.addText(String(st)); t.font = Font.heavySystemFont(20); t.centerAlignText(); t.minimumScaleFactor = 0.5;
    return w;
  }
  if (fam === "accessoryRectangular") {
    const r = w.addStack(); r.centerAlignContent();
    const sy = r.addImage(flame.image); sy.imageSize = new Size(18, 18); r.addSpacer(4);
    const t = r.addText(st + " 天連勝"); t.font = Font.heavySystemFont(17);
    const s2 = w.addText(done ? "今天已完成 ✓" : "今天還沒刷題"); s2.font = Font.semiboldSystemFont(13);
    return w;
  }

  w.backgroundColor = done ? Y : INK;
  const fg = done ? INK : Color.white();
  w.setPadding(14, 14, 12, 14);
  const top = w.addStack(); top.centerAlignContent();
  const fi = top.addImage(flame.image); fi.imageSize = new Size(26, 26); fi.tintColor = done ? INK : OR;
  top.addSpacer();
  const lbl = top.addText("小鴨刷題"); lbl.font = Font.semiboldSystemFont(12); lbl.textColor = fg; lbl.textOpacity = 0.7;
  w.addSpacer(4);
  const num = w.addText(String(st)); num.font = Font.heavyRoundedSystemFont(44); num.textColor = fg; num.minimumScaleFactor = 0.6;
  const unit = w.addText("天連勝"); unit.font = Font.boldSystemFont(14); unit.textColor = fg;
  w.addSpacer();
  if (fam === "medium" || fam === "large") {
    const row = w.addStack(); row.spacing = 6;
    const wk = ["日", "一", "二", "三", "四", "五", "六"];
    for (let i = 6; i >= 0; i--) {
      const d = shift(ds(), -i), [yy, mm, dd] = d.split("-").map(Number);
      const col = row.addStack(); col.layoutVertically(); col.centerAlignContent();
      const dot = col.addStack(); dot.size = new Size(22, 22); dot.cornerRadius = 11;
      const on = s && s.days && s.days[d], fz = s && s.frozen && s.frozen[d];
      dot.backgroundColor = on ? (done ? INK : Y) : fz ? new Color("#5fb6ff") : new Color(done ? "#1b1c22" : "#ffffff", 0.15);
      const l = col.addText(wk[new Date(yy, mm - 1, dd).getDay()]); l.font = Font.systemFont(10); l.textColor = fg; l.textOpacity = 0.7;
    }
    w.addSpacer(6);
  }
  const msg = w.addText(done ? "今天完成了 ✓" : "今天還沒刷題");
  msg.font = Font.boldSystemFont(13); msg.textColor = done ? INK : Y;
  if (s && s.xp) { const x = w.addText(s.xp + " XP"); x.font = Font.systemFont(11); x.textColor = fg; x.textOpacity = 0.6; }
  return w;
}

let state = await load();

// 更新通知：主程式版本變了就發一則通知，內容是 CHANGELOG 最新一段
try {
  const SEEN = FM.joinPath(DIR, "seen_build.txt");
  if (FM.fileExists(SEEN) && FM.isFileStoredIniCloud(SEEN) && !FM.isFileDownloaded(SEEN)) await FM.downloadFileFromiCloud(SEEN);
  const prev = FM.fileExists(SEEN) ? FM.readString(SEEN).trim() : "";
  if (prev !== DUCK_BUILD) {
    FM.writeString(SEEN, DUCK_BUILD);
    if (prev && DUCK_NEWS.length) {
      const n = new Notification();
      n.identifier = "duck-update";
      n.title = "小鴨刷題更新了 🦆";
      n.body = DUCK_NEWS.slice(0, 3).map(x => "・" + x).join("\n");
      n.openURL = URLScheme.forRunningScript();
      await n.schedule();
    }
  }
} catch (e) {}

if (config.runsInWidget) {
  Script.setWidget(buildWidget(state));
  try { await schedule(state); } catch (e) {}
  Script.complete();
} else {
  const inject = "window.__DUCK_STATE=" + JSON.stringify(state || null).replace(/</g, "\\u003c") + ";";
  const wv = new WebView();
  wv.shouldAllowRequest = req => {
    const u = req.url || "";
    if (/^https?:/.test(u) && u.indexOf("https://duck.local") !== 0 && u.indexOf("about:") !== 0) {
      try { Safari.open(u); } catch (e) {}
      return false;
    }
    if (u.indexOf("duck://save") === 0) {
      try { const q = u.split("?d=")[1]; const s = JSON.parse(decodeURIComponent(q)); if (s && s.days) { state = s; store(s); } } catch (e) {}
      return false;
    }
    return true;
  };
  await wv.loadHTML(HTML.replace("/*__STATE__*/", inject), "https://duck.local/");
  await wv.present(true);
  try {
    const j = await wv.evaluateJavaScript("JSON.stringify(window.__duckState||null)");
    if (j && j !== "null") { const s = JSON.parse(j); if (s && s.days) { state = s; store(s); } }
  } catch (e) {}
  await schedule(state);
  Script.complete();
}

};
