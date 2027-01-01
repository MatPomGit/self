'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.attributes = {}; this.dataset = {}; this.textContent = ''; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) { delete this.attributes[name]; if (name === 'value') delete this.value; }
}

async function check(language) {
  const html = fs.readFileSync('index.html', 'utf8');
  const start = html.indexOf('    async function renderProgress(){');
  const end = html.indexOf('\n    renderProgress();', start);
  assert.ok(start >= 0 && end > start);
  const target = new Element('div');
  const habilitation = new Element('div');
  const en = language === 'en';
  const rows = [
    {id:'B',project:'aaa',title:'Unknown',progress:null,status:'',description:'D'},
    {id:'A',project:'aaa',title:'Known',progress:40,habilitation:true,status:en?'Planned manuscript · T01: awaiting prerequisites':'Planowany manuskrypt · T01: oczekuje na spełnienie warunków',description:'D',nextStep:'N'},
    {id:'C',project:'zzz',title:'High',progress:85,habilitation:true,status:en?'Manuscript draft':'Manuskrypt roboczy',description:'D',nextStep:'N'},
    {id:'D',project:'zzz',title:'Tie',progress:40,status:en?'T02: to be verified':'T02: do weryfikacji',description:'D',nextStep:'N'},
    {id:'E',project:'aaa',title:'Zero',progress:0,status:en?'On hold (optional)':'Wstrzymany (opcjonalny)',description:'D',nextStep:'N'}
  ];
  const document = {
    createElement: tag => new Element(tag),
    createDocumentFragment: () => new Element('fragment'),
    createTextNode: text => ({textContent:text}),
    getElementById: id => id === 'habilitation-list' ? habilitation : target
  };
  const makeElement = (tag, cls, text) => { const el = new Element(tag); el.className = cls; el.textContent = text || ''; return el; };
  const context = {
    document, makeElement, safeHttpsUrl: () => null, tr: s => s, console,
    i18n: {language, translateManuscripts: entries => entries},
    fetch: async url => ({ok:true, json:async () => url.endsWith('.en.json') ? {} : rows})
  };
  vm.createContext(context);
  await vm.runInContext(html.slice(start, end) + '\nrenderProgress()', context);
  assert.equal(target.children.length, 2);
  const fragment = target.children[1];
  assert.equal(fragment.children.length, 1, 'one list without group headings');
  const list = fragment.children[0];
  assert.equal(list.tag, 'ol');
  assert.equal(list.children.length, 5);
  assert.deepEqual(list.children.map(row => row.children[0].children[0].textContent), ['High', 'Known', 'Tie', 'Zero', 'Unknown']);
  const known = list.children[1].children[0].children[1];
  const unknown = list.children[4].children[0].children[1];
  assert.equal(known.children[0].tag, 'progress');
  assert.equal(known.children[0].value, 40);
  assert.equal(known.children[1].textContent, '40%');
  assert.equal(unknown.children[0].tag, 'progress');
  assert.equal(unknown.children[0].value, undefined);
  const statuses = list.children.map(row => row.children[1].children.find(el => el.className === 'manuscript-status')?.textContent);
  assert.deepEqual(statuses, en
    ? ['Manuscript draft', 'T01: awaiting prerequisites', 'T02: to be verified', 'On hold (optional)', undefined]
    : ['Manuskrypt roboczy', 'T01: oczekuje na spełnienie warunków', 'T02: do weryfikacji', 'Wstrzymany (opcjonalny)', undefined]);
  const project = list.children[1].children[1].children[0];
  assert.equal(project.children.at(-1).className, 'manuscript-next');
  assert.equal(project.children.at(-1).textContent, 'Następny krok: N');
  const noNext = list.children[4].children[1].children[0];
  assert.ok(!noNext.children.some(item => item.className === 'manuscript-next'));
  assert.match(unknown.children[1].textContent, language === 'en' ? /not estimated/ : /nieoszacowany/);
  const cycle = habilitation.children[1].children[0];
  assert.deepEqual(cycle.children.map(row => row.dataset.manuscriptId), ['C', 'A']);
  assert.deepEqual(cycle.children.map(row => row.children[0].children[1].children[0].value), [85, 40]);
  assert.ok(cycle.children.every(row => row.children[2].textContent === 'D'));
}
(async () => { await check('pl'); await check('en'); console.log('Manuscript list: PASS'); })().catch(error => { console.error(error); process.exitCode = 1; });
