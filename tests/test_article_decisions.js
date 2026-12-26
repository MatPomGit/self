'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const decisionsApi = require('../docs/assets/js/article-decisions.js');
const root = path.join(__dirname, '..');
const read = p => fs.readFileSync(path.join(root, p), 'utf8');
const status = JSON.parse(read('a/status.json'));
const articles = JSON.parse(read('docs/data/in-progress.json'));
const decisions = decisionsApi.validateDecisions(status.ownerDecisions, articles);
assert.ok(decisions.length > 0);
assert.throws(() => decisionsApi.validateDecisions([...decisions, decisions[0]], articles), /powtórzona/);
assert.throws(() => decisionsApi.validateDecisions([{ ...decisions[0], source: 'https://other.example/MatPomGit/self' }], articles), /źródło/);
assert.throws(() => decisionsApi.validateDecisions([{ ...decisions[0], articleId: 'MSC-NOT-FOUND' }], articles), /Niepoprawna/);
const removedArticle = decisions[0].articleId;
const remainingArticles = articles.filter(a => a.id !== removedArticle);
const partial = decisionsApi.inspectDecisions(decisions, remainingArticles);
assert.deepEqual(partial.decisions, decisions.filter(d => d.articleId !== removedArticle));
assert.deepEqual(partial.errors.map(e => e.key), decisions.filter(d => d.articleId === removedArticle).map(d => d.key));
const duplicate = decisionsApi.inspectDecisions([...decisions, decisions[0]], articles);
assert.equal(duplicate.errors.length, 2, 'Reject both copies of an ambiguous key');
assert.ok(!duplicate.decisions.some(d => d.key === decisions[0].key));
assert.deepEqual(duplicate.decisions, decisions.slice(1));
const invalid = decisionsApi.inspectDecisions([{ ...decisions[0], source: 'https://other.example/MatPomGit/self' }, ...decisions.slice(1)], articles);
assert.equal(invalid.errors.length, 1);
assert.deepEqual(invalid.decisions, decisions.slice(1));

for (const d of decisions) {
  for (const c of d.choices) {
    const url = new URL(decisionsApi.decisionUrl(d, c));
    assert.equal(url.origin + url.pathname, 'https://github.com/MatPomGit/self/issues/new');
    assert.equal(url.searchParams.get('title'), decisionsApi.issueTitle(d, c));
    assert.equal(url.searchParams.get('body'), decisionsApi.issueBody(d, c));
    assert.ok(url.searchParams.get('body').includes(d.articleId));
    assert.ok(url.searchParams.get('body').includes(c.meaning));
    assert.ok(url.searchParams.get('body').includes(d.context));
  }
}

const [d, other] = decisions;
const [first, second] = d.choices;
const issue = (number, decision = d, choice = first, extra = {}) => ({
  number,
  title: decisionsApi.issueTitle(decision, choice),
  body: decisionsApi.issueBody(decision, choice),
  user: { login: 'MatPomGit', id: 33669232 },
  performed_via_github_app: null,
  author_association: 'OWNER',
  created_at: '2026-12-27T00:00:00Z',
  state: 'closed',
  ...extra
});
const receipts = decisionsApi.matchReceipts(decisions, [
  issue(1), issue(3, d, second, { body: decisionsApi.issueBody(d, second) + '\nDodatkowe uzasadnienie.' }),
  issue(4, d, first, { user: { login: 'other' } }),
  issue(5, d, first, { author_association: 'CONTRIBUTOR' }),
  issue(6, d, first, { pull_request: {} }),
  issue(7, { ...d, key: d.key.replace(':v1', ':v2') }),
  issue(8, d, first, { body: decisionsApi.issueBody(d, first).replace(d.articleId, other.articleId) }),
  issue(9, other, other.choices[0]),
  issue(10, d, first, { body: 'DECISION-RECORD: ' + d.key + ' ' + first.id }),
  issue(11, d, first, { user: { login: 'MatPomGit', id: 12345 } }),
  issue(12, d, first, { performed_via_github_app: { slug: 'chatgpt-codex-connector' } }),
  issue(13, d, first, { user: { login: 'Other', id: 33669232 } }),
  issue(14, d, first, { user: { login: 42, id: 33669232 } })
]);
assert.equal(receipts.size, 2);
assert.equal(receipts.get(d.key).number, 3);
assert.equal(receipts.get(d.key).choice.id, second.id);
assert.equal(receipts.get(other.key).number, 9);
assert.equal(decisionsApi.receiptUrl(3), 'https://github.com/MatPomGit/self/issues/3');
assert.equal(decisionsApi.matchReceipts([{ ...d, context: d.context + ' Zmienione warunki.' }], [issue(1)]).size, 0,
  'A changed condition invalidates an otherwise identical receipt');
assert.equal(decisionsApi.matchReceipts(decisions, [issue(1, d, first, {
  performed_via_github_app: { slug: 'chatgpt-codex-connector' }
})]).size, 0, 'An App-created issue from the owner account is not a recorded owner choice');


(async () => {
  const calls = [];
  const found = await decisionsApi.fetchReceipts(decisions, async (href, opts) => {
    const url = new URL(href);
    calls.push(url.searchParams.get('page'));
    assert.equal(url.searchParams.get('creator'), 'MatPomGit');
    assert.equal(url.searchParams.get('state'), 'all');
    assert.equal(opts.credentials, 'omit');
    return { ok: true, json: async () => calls.length === 1
      ? Array.from({ length: 100 }, (_, i) => issue(i + 100, d, first, { title: 'Unrelated' }))
      : [issue(1)] };
  });
  assert.deepEqual(calls, ['1', '2']);
  assert.equal(found.get(d.key).number, 1);
  await assert.rejects(() => decisionsApi.fetchReceipts(decisions, async () => ({ ok: false, status: 403 })), /403/);
  await assert.rejects(() => decisionsApi.fetchReceipts(decisions, async () => ({
    ok: true, json: async () => ({ message: 'Bad response' })
  })), /Nieprawidłowa/);
  await assert.rejects(() => decisionsApi.fetchReceipts(decisions, async () => ({
    ok: true, json: async () => Array(100).fill(issue(1))
  })), /Niepełny/);

  // Execute the actual dashboard script against mock DOM and network.
  const elements = new Map();
  class Element {
    constructor() { this.value = ''; this.textContent = ''; this.innerHTML = ''; this.disabled = false; this.children = []; this.events = {}; }
    addEventListener(name, listener) { this.events[name] = listener; }
    appendChild(child) { this.children.push(child); }
  }
  const doc = {
    documentElement: { dataset: { theme: 'light' } },
    getElementById(id) { if (!elements.has(id)) elements.set(id, new Element()); return elements.get(id); },
    createElement() { return new Element(); }
  };
  let apiOk = true;
  let activeArticles = articles;
  const response = async url => url === 'status.json'
    ? { ok: true, json: async () => status }
    : { ok: true, json: async () => activeArticles };
  const ctx = vm.createContext({ document: doc, ArticleDecisions: {
    ...decisionsApi,
    fetchReceipts: async active => {
      if (!apiOk) throw new Error('offline');
      const activeKeys = new Set(active.map(d => d.key));
      return new Map([...receipts].filter(([key]) => activeKeys.has(key)));
    }
  }, fetch: response, localStorage: {}, console });
  const html = read('a/index.html');
  const mainScript = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1];
  await vm.runInContext(mainScript.replace(/\n    load\(\);\s*$/, '\n    load();'), ctx);
  const el = id => doc.getElementById(id);
  assert.equal(el('kpi-total').textContent, String(articles.length));
  assert.equal(el('kpi-decisions').textContent, String(decisions.length - receipts.size));
  assert.ok(el('owner-decisions-list').innerHTML.includes('Issue #3'));
  assert.ok(el('decisions-body').innerHTML.includes('Issue #3'));
  for (const decision of decisions) {
    assert.ok(el('owner-decisions-list').innerHTML.includes('decision-' + decision.key));
    assert.ok(el('articles-body').innerHTML.includes('#decision-' + decision.key));
  }
  el('f-decision').value = 'pending';
  el('f-decision').events.input();
  assert.ok(!el('articles-body').innerHTML.includes('#decision-' + d.key));
  el('f-decision').value = 'decision';
  el('f-decision').events.input();
  assert.ok(el('articles-body').innerHTML.includes('#decision-' + d.key));
  apiOk = false;
  await el('refresh-decisions').events.click();
  assert.equal(el('kpi-decisions').textContent, '—');
  assert.match(el('decision-readback').textContent, /Nie udało/);
  assert.ok(el('owner-decisions-list').innerHTML.includes('Nie można potwierdzić zapisu'));
  assert.ok(html.includes('Z pozycją w rejestrze decyzji'));
  assert.ok(html.includes('Zapis konta MatPomGit'));
  assert.ok(!html.includes('Zapis autora · Issue'));

  // A stale catalog entry must not disable decisions for unrelated articles.
  activeArticles = remainingArticles;
  apiOk = true;
  await vm.runInContext('load()', ctx);
  assert.equal(el('decision-data-warning').hidden, false);
  assert.match(el('decision-data-warning').textContent, /Pominięto/);
  assert.equal(el('refresh-decisions').disabled, false);
  assert.ok(!el('owner-decisions-list').innerHTML.includes('decision-' + d.key));
  for (const valid of partial.decisions) {
    assert.ok(el('owner-decisions-list').innerHTML.includes('decision-' + valid.key));
  }
  const activeReceipts = [...receipts.keys()].filter(key => partial.decisions.some(d => d.key === key));
  assert.equal(el('kpi-decisions').textContent, String(partial.decisions.length - activeReceipts.length));

  console.log('Article decision registry, GitHub receipts, dashboard interactions: PASS');
})().catch(err => { console.error(err); process.exitCode = 1; });
