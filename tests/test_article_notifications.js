'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const crypto = require('node:crypto');
const { buildDigest, validateConfig } = require('../scripts/notifications/send.js');
const api = require('../docs/assets/js/article-decisions.js');
const root = require('node:path').resolve(__dirname, '..');
const read = file => fs.readFileSync(require('node:path').join(root, file), 'utf8');
const status = JSON.parse(read('a/status.json'));
const articles = JSON.parse(read('docs/data/in-progress.json'));
const decisions = api.validateDecisions(status.ownerDecisions, articles);

const open = buildDigest(status, articles, new Map());
assert.equal(open.decisions, decisions.length);
assert.ok(Number.isSafeInteger(open.tasks));
const recorded = new Map(decisions.map(d => [d.key, { number: 1 }]));
assert.equal(buildDigest(status, articles, recorded).decisions, 0);
assert.deepEqual(buildDigest({...status, ownerTasks: [
  { id: 'open', priority: 'P1', status: 'W trakcie' },
  { id: 'open', priority: 'P0', status: 'W trakcie' },
  { id: 'closed', priority: 'P0', status: 'Zakończone' },
  { id: 'later', priority: 'P2', status: 'Do wykonania' }
]}, articles, recorded), { decisions: 0, tasks: 1, items: [] });
assert.throws(() => buildDigest(status, articles, null), /Unverified/);

// Ephemeral fixture keys, no network call and no real subscription.
const server = crypto.createECDH('prime256v1');
const browser = crypto.createECDH('prime256v1');
server.generateKeys(); browser.generateKeys();
const config = {
  publicKey: server.getPublicKey().toString('base64url'),
  privateKey: server.getPrivateKey().toString('base64url'),
  subscription: { endpoint: 'https://fcm.googleapis.com/fcm/send/fixture',
    keys: { p256dh: browser.getPublicKey().toString('base64url'),
      auth: crypto.randomBytes(16).toString('base64url') } }
};
assert.equal(validateConfig(config), config);
// Verify the pinned dependency builds an encrypted Web Push request, without delivery.
const webpush = require('../scripts/notifications/node_modules/web-push');
webpush.setVapidDetails('https://matpom.pl/a/', config.publicKey, config.privateKey);
const wire = webpush.generateRequestDetails(config.subscription, JSON.stringify({test:true}), {
  TTL: 28800, topic: 'matpom-articles', timeout: 15000
});
assert.equal(wire.headers['Content-Encoding'], 'aes128gcm');
assert.equal(wire.headers.Topic, 'matpom-articles');
assert.ok(wire.headers.Authorization && wire.body.length > 60);

for (const endpoint of ['http://fcm.googleapis.com/x', 'https://other.invalid/x',
  'https://fcm.googleapis.com.evil.invalid/x', 'https://fcm.googleapis.com@evil.invalid/x']) {
  assert.throws(() => validateConfig({...config, subscription: {...config.subscription, endpoint}}));
}
assert.throws(() => validateConfig({...config, publicKey: config.subscription.keys.p256dh}));
assert.throws(() => validateConfig({...config, subscription: {...config.subscription, keys: {auth: 'bad'}}}));

(async () => {
  const handlers = {};
  const notifications = [], opened = [], focused = [];
  const self = {
    location: { origin: 'https://matpom.pl' },
    addEventListener: (name, fn) => { handlers[name] = fn; },
    registration: { showNotification: async (title, opts) => notifications.push({title, opts}) },
    clients: { matchAll: async () => [], openWindow: async url => opened.push(url) }
  };
  vm.runInNewContext(read('a/sw.js'), { self, URL });
  const invoke = async (handler, extra) => {
    let promise;
    handlers[handler]({...extra, waitUntil: p => { promise = p; }});
    await promise;
  };
  assert.deepEqual(Object.keys(handlers).sort(), ['notificationclick', 'push']);
  await invoke('push', { data: { json: () => ({ decisions: 3, tasks: 2, items: ['MSC-TEST-P01','https://evil.invalid/'], url: 'https://evil.invalid/' }) } });
  assert.match(notifications[0].opts.body, /3.*2.*MSC-TEST-P01/);
  assert.doesNotMatch(notifications[0].opts.body, /evil/);
  assert.equal(notifications[0].opts.tag, 'matpom-articles');
  await invoke('notificationclick', {notification: {close() {}, data: notifications[0].opts.data}});
  assert.equal(opened[0], 'https://matpom.pl/a/#owner-decisions-title');
  await invoke('push', { data: { json: () => ({ test: true }) } });
  assert.match(notifications[1].opts.body, /Test/);
  await invoke('push', { data: { json: () => { throw Error('bad'); } } });
  self.clients.matchAll = async () => [{
    url: 'https://matpom.pl/a/',
    navigate: async url => opened.push(url),
    focus: async () => focused.push(true)
  }];
  await invoke('notificationclick', {notification: {close() {}, data: {section: 'tasks-list'}}});
  assert.equal(opened.at(-1), 'https://matpom.pl/a/#tasks-list');
  assert.equal(focused.length, 1);
  console.log('Article notifications: digest, pairing validation, worker and deep links PASS');
})().catch(error => { console.error(error); process.exitCode = 1; });
