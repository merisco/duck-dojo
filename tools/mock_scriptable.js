// 在 Node 裡模擬 Scriptable，確認啟動器能下載並執行 core.js（小工具模式），且不丟錯
const fs = require('fs'), path = require('path');
const root = path.resolve(__dirname, '..');
const store = {}, log = [];
const mk = () => new Proxy(function () {}, { get: (t, k) => k === 'then' ? undefined : mk(), apply: () => mk(), set: () => true, construct: () => mk() });
global.FileManager = { iCloud: () => ({ documentsDirectory: () => '/d', joinPath: (a, b) => a + '/' + b, fileExists: p => p in store || p === '/d/duck-dojo', createDirectory() {}, isFileStoredIniCloud: () => false, isFileDownloaded: () => true, readString: p => store[p], writeString: (p, s) => { store[p] = s }, modificationDate: () => new Date() }) };
global.Notification = class { static async removePending() {} setTriggerDate() {} async schedule() { log.push('notif') } };
global.URLScheme = { forRunningScript: () => 'x' }; global.Color = function () {}; Color.white = () => ({}); global.Size = function () {};
global.Font = mk(); global.SFSymbol = { named: () => ({ image: {} }) }; global.Safari = { open() {} };
class St { addStack() { return new St() } addText() { return mk() } addImage() { return mk() } addSpacer() {} centerAlignContent() {} layoutVertically() {} setPadding() {} }
global.ListWidget = St; global.Script = { setWidget: () => log.push('widget'), complete() {} };
global.Request = class { async loadString() { this.response = { statusCode: 200 }; return fs.readFileSync(path.join(root, 'core.js'), 'utf8') } };
global.importModule = () => { const m = { exports: {} }; new Function('module', fs.readFileSync(path.join(root, 'core.js'), 'utf8'))(m); return m.exports };
(async () => {
  for (const fam of ['small', 'medium', 'accessoryCircular', 'accessoryRectangular', 'accessoryInline']) {
    global.config = { runsInWidget: true, widgetFamily: fam };
    await (new Function('return (async()=>{' + fs.readFileSync(path.join(root, '小鴨刷題.js'), 'utf8') + '})()'))();
  }
  if (log.filter(x => x === 'widget').length !== 5) { console.error('FAIL: widget not set', log); process.exit(1) }
  console.log('scriptable mock OK');
})().catch(e => { console.error('FAIL', e); process.exit(1) });
