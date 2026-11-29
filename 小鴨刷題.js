// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: yellow; icon-glyph: fire;
// 小鴨刷題 啟動器：每次打開自動下載最新版，沒網路時用上次的版本
const BASE = "https://raw.githubusercontent.com/merisco/duck-dojo/main/";
let FM;
try { FM = FileManager.iCloud(); FM.documentsDirectory(); } catch (e) { FM = FileManager.local(); }
const DIR = FM.joinPath(FM.documentsDirectory(), "duck-dojo");
if (!FM.fileExists(DIR)) FM.createDirectory(DIR, true);
const CORE = FM.joinPath(DIR, "core.js");

async function update(timeout) {
  try {
    const r = new Request(BASE + "core.js?t=" + Date.now());
    r.timeoutInterval = timeout;
    const code = await r.loadString();
    if (r.response && r.response.statusCode === 200 && code.indexOf("DUCK_CORE") >= 0) {
      FM.writeString(CORE, code);
      return true;
    }
  } catch (e) {}
  return false;
}

const has = FM.fileExists(CORE);
if (has && FM.isFileStoredIniCloud(CORE) && !FM.isFileDownloaded(CORE)) await FM.downloadFileFromiCloud(CORE);
if (!config.runsInWidget) {
  await update(8);
} else if (!has || Date.now() - FM.modificationDate(CORE).getTime() > 6 * 3600 * 1000) {
  await update(5);
}

if (!FM.fileExists(CORE)) {
  if (config.runsInWidget) {
    const w = new ListWidget();
    w.addText("小鴨刷題：請先在 App 內執行一次（需要網路）");
    Script.setWidget(w);
  } else {
    const a = new Alert();
    a.title = "下載失敗";
    a.message = "第一次使用需要網路，請連線後再試一次。";
    a.addAction("好");
    await a.present();
  }
  Script.complete();
} else {
  const core = importModule("duck-dojo/core.js");
  await core.run();
}
