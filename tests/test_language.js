/* Regression checks for the original wheel page and the language switch. */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const read = relative => fs.readFileSync(path.join(root, relative), 'utf8');
const html = read('index.html');
const source = read('docs/assets/js/site-i18n.js');

function loadLanguage(query) {
  const window = { location: { search: query } };
  vm.runInNewContext(source, { window, URLSearchParams });
  return window.SiteI18n;
}

const en = loadLanguage('?lang=en');
const pl = loadLanguage('?lang=pl');

assert.equal(en.language, 'en');
assert.equal(pl.language, 'pl');
assert.equal(en.translate('Wybierz'), 'Choose a');
assert.equal(en.translate('kategorię'), 'category');
assert.equal(en.translate('Dla studentów'), 'For students');
assert.equal(en.translate('E-mail'), 'Email');
assert.equal(en.translate('Ludzie Nauki'), 'People of Science');
assert.equal(pl.translate('Ludzie Nauki'), 'Ludzie Nauki');
assert.equal(en.translate('Świat większy od nas'), 'A world bigger than us');
assert.equal(en.translate('Wiele sposobów widzenia'), 'Many ways of seeing');
assert.equal(en.translate('Świat, który tworzy mózg'), 'The world our brains create');
assert.equal(en.translate('Nad czym pracuję'), 'What I work on');
assert.equal(en.translate('Największą satysfakcję daje mi'), 'What I enjoy most is');
assert.equal(en.translate('Aktualne programy badawczo-rozwojowe'), 'Current research and development programmes');
assert.equal(en.translate('Wybrane projekty i konsorcja'), 'Selected projects and consortia');
assert.equal(pl.translate('Dla studentów'), 'Dla studentów');

const lead = html.match(/<p class="lead">([^<]+)<\/p>/)[1].replace(/&nbsp;/g, '\u00a0');
const role = html.match(/<p class="role">([^<]+)<\/p>/)[1].replace(/&nbsp;/g, '\u00a0');
assert.match(en.translate(lead), /^My research integrates computer science and neuroscience/);
assert.equal(en.translate(role), 'Assistant Professor, Department of Computer and Control Engineering');
assert.equal(en.translate('Informatyka afektywna i\u00a0'), 'Affective computing and');
assert.equal(en.translate('  Wybierz  '), 'Choose a');
assert.equal(en.translate('Unknown academic label'), 'Unknown academic label');
assert.equal(pl.translate(lead), lead);
assert.equal(en.publicationMetadata('t. 25, nr 20, s. 6460 · MEiN: 100 pkt'),
  'vol. 25, no. 20, pp. 6460 · MEiN: 100 points');
assert.equal(en.publicationMetadata('20 marca 2025 · 10 stycznia 2024'), '20 March 2025 · 10 January 2024');
assert.equal(en.publicationMetadata('Microelectronic Devices, s. 28–30, paź. 2020'),
  'Microelectronic Devices, pp. 28–30, Oct. 2020');
assert.match(html, /themeToggle.setAttribute\('aria-label', action\)/);
// All Polish interface strings must have an English equivalent. Bibliographic
// titles are not in the static HTML; street names are proper nouns.
const staticPage = html.slice(html.indexOf('<body>'), html.indexOf('<script src="docs/assets/js/site-i18n.js">'))
  .replace(/<div class="research-(?:intro|work)">[\s\S]*?<\/div>/g, '');
const missingUI = [...staticPage.matchAll(/>([^<>]+)</g)]
  .map(match => match[1].replace(/&nbsp;/g, '\u00a0').trim())
  .filter(value => /[ąćęłńóśźż]/iu.test(value) && en.translate(value) === value)
  .filter(value => !['al. Powstańców Warszawy 12', '35 959 Rzeszów'].includes(value));
assert.deepEqual(missingUI, []);
assert.equal(en.translate('dr inż. Mateusz Pomianek'), 'Mateusz Pomianek, PhD, Eng.');


assert.match(html, /<svg class="wheel" id="wheel"/);
assert.equal((html.match(/<g class="grp">/g) || []).length, 5);
assert.match(html, /<nav class="language-switch" aria-label="Język strony">/);
assert.match(html, /href="\?lang=pl" hreflang="pl" lang="pl" aria-current="page"/);
assert.match(html, /href="\?lang=en" hreflang="en" lang="en"/);
assert.match(html, /<script src="docs\/assets\/js\/site-i18n.js"><\/script>/);
assert.match(html, /<img class="portrait" src="docs\/images\/self.png"/);
assert.match(html, /href="files\/"/);
assert.match(html, /loadData\('docs\/data\/projects.json'/);
assert.match(html, /loadData\('docs\/data\/publications.json'/);
assert.match(html, /fetch\('docs\/data\/in-progress.json'\)/);
assert.doesNotMatch(html, /zensical|mkdocs-material/i);

for (const match of html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)) {
  new vm.Script(match[1]);
}

const about = JSON.parse(read('docs/data/about.json'));
assert.deepEqual(Object.keys(about).sort(), ['en','pl']);
assert.equal(about.pl.title, 'O mnie');
assert.equal(about.en.title, 'About me');
for (const language of ['pl','en']) {
  assert.equal(about[language].paragraphs.length, 5, 'Five concise paragraphs in ' + language);
  assert.ok(about[language].paragraphs.every(text => text.length > 80));
}
assert.match(about.pl.paragraphs[0], /^Gdy ktoś pyta mnie, czym się zajmuję/);
assert.match(about.pl.paragraphs[2], /ludzki mózg/);
assert.match(about.pl.paragraphs[1], /kamera, czujnik termiczny czy lidar/i);
assert.match(about.pl.paragraphs[3], /Instytucie Optoelektroniki/);
assert.match(about.pl.paragraphs[4], /Największą satysfakcję daje mi/);
assert.match(about.en.paragraphs[0], /^When someone asks me what I do/);
assert.match(about.en.paragraphs[3], /Institute of Optoelectronics/);
assert.match(about.en.paragraphs[4], /What gives me the greatest satisfaction/);
assert.ok(html.includes('<div class="research-intro" id="research-intro"></div>'));
assert.ok(!html.includes('id="research-work"'));
assert.ok(!html.includes('id="research-summary"'));
assert.ok(html.includes("fetch('docs/data/about.json')"));
assert.doesNotMatch(html, /Gdy ktoś pyta mnie, czym się zajmuję/);
assert.doesNotMatch(source, /const researchParagraphs/);
assert.equal(en.translate('Wczytywanie opisu…'), 'Loading biography…');
assert.equal(en.translate('Nie udało się wczytać opisu.'), 'Could not load the biography.');

const projects = JSON.parse(read('docs/data/projects.json'));
const projectTranslations = JSON.parse(read('docs/data/projects.en.json'));
assert.equal(projects.length, projectTranslations.length);
assert.equal(new Set(projects.map(x => x.title)).size, projects.length);
assert.equal(new Set(projectTranslations.map(x => x.sourceTitle)).size, projects.length);

const reordered = [...projectTranslations].reverse();
const localizedProjects = en.translateProjects(projects, reordered);
assert.equal(localizedProjects.length, projects.length);
for (let index = 0; index < projects.length; index++) {
  const sourceProject = projects[index];
  const translation = projectTranslations.find(x => x.sourceTitle === sourceProject.title);
  assert.ok(translation, sourceProject.title);
  assert.equal(localizedProjects[index].title, translation.title);
  assert.equal(localizedProjects[index].period, translation.period);
  assert.equal(localizedProjects[index].description, translation.description);
}
assert.throws(() => en.translateProjects(projects, projectTranslations.slice(1)), /mismatch|Missing/);
assert.throws(() => en.translateProjects(projects, [projectTranslations[0], ...projectTranslations.slice(0, -1)]), /Duplicate/);

const progress = JSON.parse(read('docs/data/in-progress.json'));
const manuscriptTranslations = JSON.parse(read('docs/data/in-progress.en.json'));
assert.equal(progress.length, Object.keys(manuscriptTranslations).length);
assert.equal(new Set(progress.map(x => x.id)).size, progress.length);
assert.ok(progress.every(paper => Number.isFinite(paper.progress) && paper.progress >= 0 && paper.progress <= 100), 'Every manuscript has an estimated percentage');
for (const id of ['MSC-AR-P01', 'MSC-IRT-P03', 'MSC-SYNC-P01', 'MSC-AD-P02', 'MSC-EDU-P01']) assert.ok(progress.some(paper => paper.id === id), id);
for (const paper of en.translateManuscripts(progress, manuscriptTranslations)) {
  const original = progress.find(entry => entry.id === paper.id);
  assert.equal(paper.title, manuscriptTranslations[paper.id].title);
  assert.ok(original.title.trim() && paper.title.trim());
  assert.notEqual(paper.title, original.title, `Localised title required for ${paper.id}`);
  assert.equal(paper.progress, original.progress);
  assert.equal(paper.status, manuscriptTranslations[paper.id].status || original.status);
  assert.equal(paper.description, manuscriptTranslations[paper.id].description);
  assert.equal(paper.habilitation, original.habilitation);
  assert.ok(paper.description.trim());
}
assert.equal(en.translate('Droga ku habilitacji'), 'Path to habilitation');
assert.deepEqual(progress.filter(paper => paper.habilitation).map(paper => paper.id).sort(), ['MSC-ADHD-P07', 'MSC-AFFECT-P03', 'MSC-IRT-P03', 'MSC-IRT-P04', 'MSC-IRT-P06', 'MSC-IRT-P08', 'MSC-SYNC-P02']);
assert.ok(progress.every((paper, index) => !index || progress[index - 1].progress >= paper.progress), 'Catalogue descending by progress');
assert.ok(progress.every(paper => !/Temat opisany w rejestrze projektu/.test(paper.description)));
assert.equal(progress.find(paper => paper.id === 'MSC-ATTACH-P01').status, 'Zgłoszony do czasopisma');
assert.ok(progress.every(paper => !paper.legacyRecord && !paper.nextGate && !paper.publicListingReviewRequired), 'Public catalogue contains no legacy operational records');
assert.ok(progress.every(paper => paper.ministerialPoints == null || !/2024/.test(paper.pointsBasis || '') || paper.pointsStatus === 'historical_2024'), 'Points from the 2024 list are explicitly marked');
const expectedJournalPoints = { 'MSC-CP-P03': 100, 'MSC-CP-P04': 100, 'MSC-EDU-P01': 40, 'MSC-IRT-P06': 70, 'MSC-AFFECT-P03': 140, 'MSC-AFFECT-P06': 70, 'MSC-MUS-P01': 100, 'MSC-SYNC-P02': 200 };
for (const [id, points] of Object.entries(expectedJournalPoints)) {
  const paper = progress.find(entry => entry.id === id);
  assert.equal(paper.ministerialPoints, points, id);
  assert.equal(paper.pointsStatus, 'historical_2024', id);
  assert.equal(manuscriptTranslations[id].ministerialPoints, points, id);
}
for (const [id, points] of Object.entries({"MSC-CP-P01":100,"MSC-CP-P02":100,"MSC-IRT-P03":200,"MSC-IRT-P04":200,"MSC-IRT-P08":200,"MSC-AGN-P01":70,"MSC-APH-P02":70,"MSC-AD-P01":70,"MSC-STROKE-P01":70,"MSC-AGN-P02":70,"MSC-APH-P01":70,"MSC-STROKE-P02":70,"MSC-RVI-P07":140,"MSC-RVI-P02":100,"MSC-RVI-P03":140,"MSC-RVI-P05":200,"MSC-RVI-P06":100,"MSC-AFFECT-P01":140,"MSC-AFFECT-P04":200,"MSC-AFFECT-P06":70,"MSC-AFFECT-P08":200})) {
  const paper = progress.find(entry => entry.id === id);
  assert.equal(paper.ministerialPoints, points, id);
  assert.equal(paper.pointsStatus, 'historical_2024', id);
  assert.equal(paper.journalConfirmed, false, id);
  assert.equal(manuscriptTranslations[id].ministerialPoints, points, id);
}
assert.ok(progress.every(paper => !paper.projectUrl || !/arc-music|msc-hri-safety/.test(paper.projectUrl)));
for (const id of ['MSC-CP-P01','MSC-CP-P02','MSC-CP-P03','MSC-CP-P04']) assert.ok(progress.some(paper => paper.id === id));
const optionalNext = [{ ...progress[0], nextStep: 'Kolejny krok' }];
assert.throws(() => en.translateManuscripts(optionalNext, { [progress[0].id]: manuscriptTranslations[progress[0].id] }), /Missing translation/);
const localizedNext = en.translateManuscripts(optionalNext, { [progress[0].id]: { ...manuscriptTranslations[progress[0].id], nextStep: 'Next task' } });
assert.equal(localizedNext[0].nextStep, 'Next task');
const missing = { ...manuscriptTranslations };
delete missing[progress[0].id];
assert.throws(() => en.translateManuscripts(progress, missing), /mismatch|Missing/);

const missingTitle = { ...manuscriptTranslations, [progress[0].id]: { ...manuscriptTranslations[progress[0].id], title: '' } };
assert.throws(() => en.translateManuscripts(progress, missingTitle), /Missing translation/);

console.log('[DONE] Bilingual wheel, translations, project identity and manuscript data: PASS');
