'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const decisionsApi = require('../../docs/assets/js/article-decisions.js');
const root = path.resolve(__dirname, '../..');
const PUSH_ORIGINS = new Set([
  'https://fcm.googleapis.com',
  'https://updates.push.services.mozilla.com'
]);

function decodeKey(value, size) {
  if (typeof value !== 'string' || !/^[A-Za-z0-9_-]+$/.test(value)) throw new Error('Invalid key');
  const bytes = Buffer.from(value, 'base64url');
  if (bytes.length !== size || bytes.toString('base64url') !== value) throw new Error('Invalid key');
  return bytes;
}

function validateConfig(config) {
  const sub = config?.subscription;
  const endpoint = new URL(sub?.endpoint);
  if (!PUSH_ORIGINS.has(endpoint.origin) || endpoint.username || endpoint.password ||
      endpoint.hash || endpoint.search || endpoint.pathname === '/') throw new Error('Invalid endpoint');
  const publicKey = decodeKey(config.publicKey, 65);
  const privateKey = decodeKey(config.privateKey, 32);
  const ec = crypto.createECDH('prime256v1');
  ec.setPrivateKey(privateKey);
  if (!ec.getPublicKey().equals(publicKey)) throw new Error('Mismatched VAPID keys');
  const browserKey = decodeKey(sub.keys?.p256dh, 65);
  crypto.ECDH.convertKey(browserKey, 'prime256v1');
  decodeKey(sub.keys?.auth, 16);
  return config;
}

function buildDigest(status, articles, receipts) {
  if (!(receipts instanceof Map) || !Array.isArray(status.ownerTasks)) throw new Error('Unverified dashboard');
  const decisions = decisionsApi.validateDecisions(status.ownerDecisions, articles);
  const pending = decisions.filter(d => !receipts.has(d.key));
  // A Task with a pending decision is already represented by the decision count.
  const decisionTasks = new Set(decisions.map(d => d.taskId).filter(Boolean));
  const tasks = status.ownerTasks.filter(t => t && ['P0', 'P1'].includes(t.priority) &&
    ['W trakcie', 'Do wykonania', 'Otwarte', 'Oczekuje na decyzję'].includes(t.status) &&
    !(t.status === 'Oczekuje na decyzję' && decisionTasks.has(t.id)));
  const taskIds = [...new Set(tasks.map(t => t.id))];
  const items = [...new Set([...taskIds, ...pending.map(d => d.articleId)])]
    .filter(id => typeof id === 'string' && /^[A-Z0-9-]{3,48}$/.test(id)).slice(0, 3);
  return { decisions: pending.length, tasks: taskIds.length, items };
}

async function main() {
  const secret = process.env.ARTICLES_PUSH_CONFIG;
  if (!secret) {
    if (process.argv.includes('--test')) throw new Error('Not configured');
    console.log('Powiadomienia nie zostały skonfigurowane.');
    return;
  }
  const config = validateConfig(JSON.parse(secret));
  delete process.env.ARTICLES_PUSH_CONFIG;
  let payload = { test: true };
  if (!process.argv.includes('--test')) {
    const status = JSON.parse(fs.readFileSync(path.join(root, 'a/status.json'), 'utf8'));
    const articles = JSON.parse(fs.readFileSync(path.join(root, 'docs/data/in-progress.json'), 'utf8'));
    const decisions = decisionsApi.validateDecisions(status.ownerDecisions, articles);
    const receipts = await decisionsApi.fetchReceipts(decisions, (url, opts) =>
      fetch(url, { ...opts, headers: process.env.GITHUB_TOKEN
        ? { Authorization: 'Bearer ' + process.env.GITHUB_TOKEN } : {} }));
    payload = buildDigest(status, articles, receipts);
    if (!payload.decisions && !payload.tasks) {
      console.log('Brak pilnych spraw.');
      return;
    }
  }
  const webpush = require('web-push');
  webpush.setVapidDetails('https://matpom.pl/a/', config.publicKey, config.privateKey);
  try {
    await webpush.sendNotification(config.subscription, JSON.stringify(payload), {
      TTL: 28800, topic: 'matpom-articles', timeout: 15000
    });
    console.log('Usługa Web Push przyjęła powiadomienie.');
  } catch (error) {
    if ([404, 410].includes(error.statusCode)) {
      console.error('Subskrypcja wygasła. Powiąż telefon ponownie i zaktualizuj sekret.');
      process.exitCode = 1;
    } else throw error;
  }
}

if (require.main === module) main().catch(() => {
  // Never emit endpoint, key, API response body, headers, or the secret.
  console.error('Nie wysłano powiadomienia. Sprawdź konfigurację i dostępność API.');
  process.exitCode = 1;
});
module.exports = { buildDigest, validateConfig };
