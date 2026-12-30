// node apps-script/test.js   Runs Code.gs against stand-ins for Google's services.
const fs = require('fs'), vm = require('vm'), assert = require('assert'), path = require('path');
const root = path.join(__dirname, '..');
function world({handle = '@stillrollingcinema', live = [], queue = 'quiz-four-movies-four-languages\n\nmanichitrathazhu-four-remakes\n../bad\n', fail = false, locked = false} = {}) {
  const w = {props: {}, sent: [], triggers: [], live: [...live]};
  const res = (body, headers = {}) => ({getContentText: () => String(body), getHeaders: () => headers, getBlob: () => ({getBytes: () => body})});
  let pending;
  const ctx = {
    console: {log() {}},
    LockService: {getScriptLock: () => ({tryLock: () => !locked, releaseLock() {}})},
    PropertiesService: {getScriptProperties: () => ({getProperty: k => w.props[k] || null, setProperty: (k, v) => { w.props[k] = v; }, getProperties: () => ({...w.props}), deleteProperty: k => { delete w.props[k]; }})},
    ScriptApp: {getOAuthToken: () => 'T', getProjectTriggers: () => [...w.triggers], deleteTrigger: t => { w.triggers = w.triggers.filter(x => x !== t); },
      newTrigger: f => ({timeBased: () => ({everyHours: h => ({create: () => w.triggers.push({f, h})})})})},
    YouTube: {Channels: {list: () => ({items: handle ? [{snippet: {customUrl: handle}, contentDetails: {relatedPlaylists: {uploads: 'U'}}}] : undefined})},
      PlaylistItems: {list: () => ({items: w.live.map(title => ({snippet: {title}}))})}},
    UrlFetchApp: {fetch(url, o) {
      const raw = 'https://raw.githubusercontent.com/aneer2255/stillrollingcinema/main/';
      if (url === raw + 'queue.txt') return res(queue);
      if (url.startsWith(raw)) return res(fs.readFileSync(path.join(root, url.slice(raw.length)), url.endsWith('.txt') ? 'utf8' : null));
      if (o.method === 'post') { if (w.refuse) throw new Error('403'); assert.equal(o.headers.Authorization, 'Bearer T'); pending = JSON.parse(o.payload); return res('', {Location: 'https://up'}); }
      assert.equal(url, 'https://up');
      if (fail) throw new Error('cut off');
      w.sent.push({...pending, bytes: o.payload.length}); w.live.push(pending.snippet.title);
      return res(JSON.stringify({id: 'id' + w.sent.length}));
    }},
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, 'Code.gs'), 'utf8'), ctx);
  return Object.assign(w, {ctx});
}
let w = world(); w.ctx.setup();
assert.equal(w.sent.length, 1); assert.equal(w.triggers.length, 1);
assert.equal(w.sent[0].bytes, fs.statSync(path.join(root, 'videos/quiz-four-movies-four-languages.mp4')).size);
assert.equal(w.sent[0].status.privacyStatus, 'public'); assert(w.sent[0].snippet.description && w.sent[0].snippet.tags.length);
w.ctx.setup(); assert.equal(w.sent.length, 2, 'the next Short'); assert.equal(w.triggers.length, 1, 'one timer only');
w.ctx.publishNext(); assert.equal(w.sent.length, 2, 'nothing twice');
const title = fs.readFileSync(path.join(root, 'videos/quiz-four-movies-four-languages.txt'), 'utf8').split('\n')[0];
w = world({live: [title], queue: 'quiz-four-movies-four-languages'}); w.ctx.publishNext(); assert.equal(w.sent.length, 0, 'published by another route');
for (const handle of ['@someoneelse', null]) { w = world({handle}); assert.throws(() => w.ctx.setup(), /Nothing was uploaded/); assert.equal(w.triggers.length, 0); }
w = world({fail: true, queue: 'quiz-four-movies-four-languages'}); assert.throws(() => w.ctx.publishNext()); w.ctx.publishNext(); assert.match(w.props['quiz-four-movies-four-languages'], /^started/);
w = Object.assign(world({queue: 'quiz-four-movies-four-languages'}), {refuse: true}); assert.throws(() => w.ctx.publishNext(), /403/); assert.deepEqual(w.props, {}, 'a refusal leaves no mark');
w = world({queue: 'quiz-four-movies-four-languages'}); w.props['quiz-four-movies-four-languages'] = 'started x'; w.ctx.publishNext(); assert.equal(w.sent.length, 0); w.ctx.setup(); assert.equal(w.sent.length, 1, 'setup tries again');
w = world({live: [title], queue: 'quiz-four-movies-four-languages'}); w.props['quiz-four-movies-four-languages'] = 'started x'; w.ctx.setup(); assert.equal(w.sent.length, 0, 'but never twice');
JSON.parse(fs.readFileSync(path.join(__dirname, 'appsscript.json')));
w = world({locked: true}); w.ctx.publishNext(); assert.equal(w.sent.length, 0);
console.log('All checks passed');
