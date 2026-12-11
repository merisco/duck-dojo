// 在 Node 裡模擬 Scriptable，確認啟動器能下載並執行 core.js（小工具模式），且不丟錯
const fs = require('fs'), path = require('path');
const root = path.resolve(__dirname, '..');
const store = {}, log = [];
const mk = () => new Proxy(function () {}, { get: (t, k) => k === 'then' ? undefined : mk(), apply: () => mk(), set: () => true, construct: () => mk() });
global.FileManager = { iCloud: () => ({ documentsDirectory: () => '/d', joinPath: (a, b) => a + '/' + b, fileExists: p => p in store || p === '/d/duck-dojo', createDirectory() {}, isFileStoredIniCloud: () => false, isFileDownloaded: () => true, readString: p => store[p], writeString: (p, s) => { store[p] = s }, modificationDate: () => new Date() }) };
const notes = [], removed = [];
global.Notification = class { static async removePending(ids) { removed.push(...ids) } setTriggerDate(d) { this.at = d } async schedule() { log.push('notif'); notes.push(this) } };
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
  // 每日提醒：用固定的「現在」跑小工具模式，檢查排出的通知
  const RealDate = Date, fail = m => { console.error('FAIL: 提醒 ' + m, notes.map(n => n.identifier + '@' + (n.at && n.at.toString().slice(0, 21)) + ' ' + n.body)); process.exit(1) };
  const runAt = async (nowArgs, st) => {
    const FIXED = new RealDate(...nowArgs).getTime();
    global.Date = class extends RealDate { constructor(...a) { a.length ? super(...a) : super(FIXED) } static now() { return FIXED } };
    notes.length = 0; removed.length = 0; store['/d/duck-dojo/state.json'] = JSON.stringify(st);
    global.config = { runsInWidget: true, widgetFamily: 'small' };
    try { await (new Function('return (async()=>{' + fs.readFileSync(path.join(root, '小鴨刷題.js'), 'utf8') + '})()'))() } finally { global.Date = RealDate }
    const r = notes.filter(n => /^duck-/.test(n.identifier) && n.identifier !== 'duck-update');
    return r.map(n => ({ id: n.identifier, day: n.at.getDate() - new RealDate(...nowArgs).getDate(), h: n.at.getHours(), body: n.body }));
  };
  const day = (y, m, d) => y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
  // 2026-12-15 10:00，昨天、前天有上課（連續 2 天），今天還沒上
  let r = await runAt([2026, 11, 15, 10, 0, 0], { days: { [day(2026, 12, 14)]: 1, [day(2026, 12, 13)]: 1 }, remindAt: 21 });
  if (!removed.includes('duck-r0') || !removed.includes('duck-7')) fail('沒有先清掉舊的補提醒');
  const t0 = r.filter(x => x.day === 0).map(x => x.h + ':' + x.id).join(',');
  if (t0 !== '21:duck-0,23:duck-r0') fail('今天沒上課應該 21:00、23:00 各一次，實際 ' + t0);
  if (r.length !== 16) fail('8 天應該共 16 則，實際 ' + r.length);
  const late = r.find(x => x.id === 'duck-r0');
  if (!/連續 2 天快斷了/.test(late.body) || !/只剩 1 小時/.test(late.body)) fail('23:00 的補提醒要提到連勝與剩下時間');
  // 今天已經上過課：今天一則都不排
  r = await runAt([2026, 11, 15, 10, 0, 0], { days: { [day(2026, 12, 15)]: 1 }, remindAt: 21 });
  if (r.some(x => x.day === 0)) fail('今天上過課還排了今天的提醒');
  if (r.length !== 14) fail('上過課後應該排明天起 7 天×2，實際 ' + r.length);
  // 22:30：21:00 已過、23:00 還沒到 → 只剩 23:00 那則
  r = await runAt([2026, 11, 15, 22, 30, 0], { days: { [day(2026, 12, 14)]: 1 }, remindAt: 21 });
  if (r.filter(x => x.day === 0).map(x => x.id).join() !== 'duck-r0') fail('22:30 應該只剩 23:00 的補提醒');
  // 關掉補提醒、提醒 22:00、不提醒、舊使用者沒有 remindAt
  r = await runAt([2026, 11, 15, 10, 0, 0], { days: { [day(2026, 12, 14)]: 1 }, remindAt: 21, remind2: false });
  if (r.length !== 8 || r.some(x => /^duck-r/.test(x.id))) fail('remind2 關掉後不能有補提醒');
  r = await runAt([2026, 11, 15, 10, 0, 0], { days: { [day(2026, 12, 14)]: 1 }, remindAt: 22 });
  if (r.length !== 8 || r.some(x => x.h !== 22)) fail('22:00 提醒不該補（會超過午夜）');
  r = await runAt([2026, 11, 15, 10, 0, 0], { days: { [day(2026, 12, 14)]: 1 }, remindAt: -1 });
  if (r.length) fail('不提醒時不能排任何通知');
  r = await runAt([2026, 11, 15, 10, 0, 0], { days: { [day(2026, 12, 14)]: 1 } });
  if (r.length !== 16 || r[0].h !== 21 || r[1].h !== 23) fail('舊使用者（沒有 remindAt）預設 21:00＋23:00');
  r = await runAt([2026, 11, 15, 9, 0, 0], { days: {}, remindAt: 8 });
  if (!r.find(x => x.id === 'duck-r0' && x.h === 10 && /剛剛的提醒/.test(x.body) && !/連續/.test(x.body))) fail('8:00 提醒應該 10:00 補，且沒有連勝時不提連勝');
  console.log('scriptable mock OK（含每日提醒 7 種情境）');
})().catch(e => { console.error('FAIL', e); process.exit(1) });
