/* Dashboard decision records. The browser never writes to GitHub. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ArticleDecisions = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const OWNER = 'MatPomGit';
  const OWNER_ID = 33669232;
  const REPO = 'self';
  const ISSUES = 'https://github.com/' + OWNER + '/' + REPO + '/issues';
  const API = 'https://api.github.com/repos/' + OWNER + '/' + REPO + '/issues';
  const KEY = /^[A-Z0-9-]+:v[1-9][0-9]*$/;
  const CHOICE = /^[A-Z][A-Z0-9_]*$/;
  const ARTICLE = /^MSC-[A-Z0-9-]+$/;

  function inspectDecisions(data, articles) {
    if (!Array.isArray(data)) throw new Error('Niepoprawny rejestr decyzji');
    const articleIds = new Set(articles.map(a => a.id));
    const keyCounts = new Map();
    for (const d of data) {
      if (typeof d?.key === 'string') keyCounts.set(d.key, (keyCounts.get(d.key) || 0) + 1);
    }
    const decisions = [];
    const errors = [];
    for (const d of data) {
      try {
        if (!d || typeof d.key !== 'string' || !KEY.test(d.key) ||
            typeof d.articleId !== 'string' || !ARTICLE.test(d.articleId) ||
            !articleIds.has(d.articleId) || !d.key.startsWith(d.articleId + '-') ||
            keyCounts.get(d.key) !== 1 ||
            typeof d.title !== 'string' || !d.title.trim() ||
            typeof d.context !== 'string' || !d.context.trim() ||
            !Array.isArray(d.choices) || d.choices.length < 2) {
          throw new Error('Niepoprawna lub powtórzona decyzja');
        }
        const source = new URL(d.source);
        if (typeof d.source !== 'string' || source.origin !== 'https://github.com' ||
            source.username || source.password || !source.pathname.startsWith('/' + OWNER + '/')) {
          throw new Error('Nieprawidłowe źródło decyzji');
        }
        const choices = new Set();
        for (const c of d.choices) {
          if (!c || typeof c.id !== 'string' || !CHOICE.test(c.id) || choices.has(c.id) ||
              typeof c.label !== 'string' || !c.label.trim() ||
              typeof c.meaning !== 'string' || !c.meaning.trim()) {
            throw new Error('Niepoprawna opcja decyzji');
          }
          choices.add(c.id);
        }
        decisions.push(d);
      } catch (error) {
        errors.push({ key: typeof d?.key === 'string' ? d.key : 'brak ID', message: error.message });
      }
    }
    return { decisions, errors };
  }

  // CI requires every registry entry to be valid. The UI can retain valid entries.
  function validateDecisions(data, articles) {
    const { decisions, errors } = inspectDecisions(data, articles);
    if (errors.length) throw new Error(errors.map(e => e.message + ': ' + e.key).join('; '));
    return decisions;
  }

  function issueTitle(d, c) {
    return '[Decyzja /a] ' + d.key + ' ' + c.id;
  }

  function issueBody(d, c) {
    return [
      'Rejestr decyzji właściciela z matpom.pl/a',
      '',
      'Artykuł: ' + d.articleId,
      'Decyzja: ' + d.title,
      'Warunki: ' + d.context,
      'Wybór: ' + c.label,
      'Zakres: ' + c.meaning,
      'Źródło: ' + d.source,
      '',
      'Ta decyzja nie zastępuje wymaganych dowodów, recenzji, zgód etycznych,',
      'autoryzacji publikacji, kosztów ani operacji technicznych.',
      '',
      'DECISION-RECORD: ' + d.key + ' ' + c.id,
      '',
      'Uzasadnienie (opcjonalne, wyłącznie informacje publiczne):'
    ].join('\n');
  }

  function decisionUrl(d, c) {
    const url = new URL(ISSUES + '/new');
    url.searchParams.set('title', issueTitle(d, c));
    url.searchParams.set('body', issueBody(d, c));
    return url.href;
  }

  function receiptUrl(number) {
    return ISSUES + '/' + number;
  }

  function matchReceipts(decisions, issues) {
    const lookup = new Map();
    for (const d of decisions) {
      for (const c of d.choices) lookup.set(issueTitle(d, c), { d, c });
    }
    const result = new Map();
    for (const issue of issues) {
      // Attribution to the known account is not proof of personal manual action.
      // Do not accept records visibly created via a GitHub App.
      if (!issue || issue.pull_request || issue.user?.id !== OWNER_ID ||
          typeof issue.user?.login !== 'string' || issue.user.login.toLowerCase() !== OWNER.toLowerCase() ||
          issue.performed_via_github_app != null ||
          issue.author_association !== 'OWNER' || !Number.isSafeInteger(issue.number) || issue.number < 1 ||
          typeof issue.body !== 'string' || typeof issue.created_at !== 'string' ||
          !Number.isFinite(Date.parse(issue.created_at))) continue;
      const match = lookup.get(issue.title);
      if (!match) continue;
      const { d, c } = match;
      // Exact version, article, conditions, scope and choice. An optional rationale may follow.
      const expected = issueBody(d, c);
      const body = issue.body.replace(/\r\n/g, '\n').trimEnd();
      if (body !== expected && !body.startsWith(expected + '\n') && !body.startsWith(expected + ' ')) continue;
      const previous = result.get(d.key);
      if (!previous || issue.number > previous.number) {
        result.set(d.key, { choice: c, number: issue.number, date: issue.created_at });
      }
    }
    return result;
  }

  async function fetchReceipts(decisions, fetcher = fetch) {
    const issues = [];
    // Query only issues by the owner. Closed issues remain valid historical records.
    for (let page = 1; page <= 10; page++) {
      const url = new URL(API);
      url.search = new URLSearchParams({
        creator: OWNER, state: 'all', sort: 'created', direction: 'desc',
        per_page: '100', page: String(page)
      }).toString();
      const response = await fetcher(url.href, { cache: 'no-store', credentials: 'omit' });
      if (!response.ok) throw new Error('GitHub API: ' + response.status);
      const records = await response.json();
      if (!Array.isArray(records)) throw new Error('Nieprawidłowa odpowiedź GitHub');
      issues.push(...records);
      if (records.length < 100) return matchReceipts(decisions, issues);
    }
    // Never interpret an incomplete history as the absence of a decision.
    throw new Error('Niepełny odczyt rejestru GitHub');
  }

  return { inspectDecisions, validateDecisions, issueTitle, issueBody, decisionUrl, receiptUrl, matchReceipts, fetchReceipts };
});
