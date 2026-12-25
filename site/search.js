'use strict';

const input = document.getElementById('query');
const results = document.getElementById('results');
const hits = document.getElementById('hits');
const status = document.getElementById('status');
const scope = document.getElementById('search-scope');
const more = document.getElementById('search-more');
const batchSize = 10;
const normalize = text => text.toLowerCase().replaceAll('ё', 'е');
const tokenize = text => normalize(text).match(/[\p{L}\p{N}_]+(?:\.[\p{L}\p{N}_]+)*/gu) || [];
const stop = new Set('как чем что этот это из по и а в с для или через после где почему найти сделать посчитать можно мне нужно'.split(' '));
const vocabulary = [
  ['мердж', 'джоин', 'склеить', 'склейка', 'слить', 'соединить', 'объединить', 'merge', 'join'],
  ['групбай', 'группировка', 'группировать', 'groupby', 'aggregate', 'агрегация', 'agg'],
  ['ретеншн', 'ретеншен', 'удержание', 'retention', 'кохорта', 'когорта', 'cohort'],
  ['пропуск', 'пустой', 'пустые', 'нан', 'nan', 'nat', 'null', 'isna', 'dropna'],
  ['дубли', 'дубль', 'повтор', 'дубликаты', 'duplicated', 'drop_duplicates'],
  ['датафрейм', 'датафреймы', 'dataframe', 'таблица'],
  ['фильтр', 'отобрать', 'отбор', 'фильтрация', 'loc', 'маска'],
  ['хитмап', 'тепловая', 'heatmap', 'теплокарта'],
  ['график', 'диаграмма', 'plot', 'визуализация'],
  ['твинкс', 'twinx', 'ax.twinx', 'правая ось', 'вторая ось'],
  ['апи', 'api', 'requests'],
  ['джсон', 'джейсон', 'json', 'json_normalize'],
  ['эксель', 'excel', 'xlsx', 'read_excel'],
  ['сиэсви', 'csv', 'read_csv'],
  ['пандас', 'pandas'],
  ['нампай', 'нумпай', 'numpy', 'np'],
  ['лямбда', 'lambda'],
  ['медиана', 'median'],
  ['уникальные', 'разные', 'nunique'],
  ['пробник', 'демка', 'демо', 'вариант'],
];
const categories = {
  quick: 'Ответы',
  learn: 'С нуля',
  notes: 'Шпаргалка',
  reference: 'Справочник',
  practice: 'Пробники',
};
const bonuses = {quick: 9, learn: 5, notes: 3, reference: 0, practice: 0};
let visible = batchSize;

function wordSet(text) {
  const values = tokenize(text);
  return new Set(values.flatMap(value => value.includes('.') ? [value, value.split('.').at(-1)] : [value]));
}

let index;

function getIndex() {
  index ??= [...document.querySelectorAll('[data-search][data-kind]')].map(entry => {
    const title = entry.querySelector('summary, h2, h3, th').textContent.trim();
    const category = entry.dataset.kind;
    const context = entry.dataset.context || '';
    const clue = entry.querySelector('[data-answer] p, :scope > p, :scope > div > p, :scope > ol > li, :scope > td > p');
    const introduction = clue?.textContent.trim().replace(/\s+/gu, ' ') || '';
    const paragraphs = [...entry.querySelectorAll('p, li, dd')]
      .filter(node => node.closest('[data-search][data-kind]') === entry)
      .map(node => node.textContent.trim().replace(/\s+/gu, ' '));
    const code = entry.querySelector('pre code');
    const body = [...entry.children]
      .filter(node => !node.matches('[data-search][data-kind]'))
      .map(node => node.textContent).join(' ');
    const titleText = normalize(title);
    return {
      entry, title, titleText, category, context, introduction, paragraphs, code,
      titleWords: wordSet(title),
      tags: wordSet(entry.dataset.search + ' ' + context),
      body: wordSet(body),
    };
  });
  return index;
}

function adjacentTypo(a, b) {
  if (a === b || Math.abs(a.length - b.length) > 1) return false;
  const i = [...a].findIndex((ch, index) => ch !== b[index]);
  if (a.length === b.length) {
    return i >= 0 && (a.slice(i + 1) === b.slice(i + 1) ||
      (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2)));
  }
  const short = a.length < b.length ? a : b;
  const long = a.length < b.length ? b : a;
  const j = i < 0 ? short.length : i;
  return short.slice(j) === long.slice(j + 1);
}

function hasPrefix(values, term) {
  if (!/^[а-я]{5,}$/u.test(term)) return false;
  const stem = term.slice(0, -2);
  return [...values].some(value => value.length >= stem.length + 1 && value.startsWith(stem));
}

function matching(term, item, aliases, fuzzy) {
  if (item.titleWords.has(term)) return 16;
  if (item.tags.has(term)) return 10;
  if (hasPrefix(item.titleWords, term)) return 10;
  if (aliases.some(alias => item.titleWords.has(alias))) return 8;
  if (aliases.some(alias => item.tags.has(alias))) return 6;
  if (hasPrefix(item.tags, term)) return 6;
  if (item.body.has(term)) return 4;
  if (aliases.some(alias => item.body.has(alias))) return 2;
  if (hasPrefix(item.body, term)) return 2;
  if (fuzzy && /^[a-zа-я_]{5,}$/u.test(term) &&
      [...item.titleWords, ...item.tags].some(candidate => adjacentTypo(term, candidate))) return 2;
  return 0;
}

function rank(query, category, fuzzy = false) {
  const terms = [...new Set(tokenize(query).filter(term => !stop.has(term)))];
  if (!terms.length) return [];
  const alternatives = terms.map(term => vocabulary.find(group => group.includes(term)) || []);
  const phrase = terms.join(' ');
  const ranked = getIndex().filter(item => category === 'all' || item.category === category)
    .map(item => {
      const weights = terms.map((term, i) => matching(term, item, alternatives[i], fuzzy));
      const coverage = weights.filter(Boolean).length;
      const titlePhrase = tokenize(item.title).filter(term => !stop.has(term)).join(' ');
      const phraseBonus = titlePhrase === phrase ? 24 : terms.length > 1 && titlePhrase.includes(phrase) ? 12 : 0;
      const taskHint = /(?:пробник|демк|задач|упражнен)/u.test(normalize(query)) && item.category === 'practice' ? 8 : 0;
      const sectionBoost = item.entry.id.startsWith('solution-') ? 5 : item.entry.id.startsWith('guide-') ? -8 : 0;
      return {
        item, coverage,
        points: weights.reduce((sum, score) => sum + score, 0) + phraseBonus + bonuses[item.category] + taskHint + sectionBoost,
      };
    }).filter(row => row.coverage > 0)
    .sort((a, b) => b.coverage - a.coverage || b.points - a.points);
  const cutoff = Math.max(1, (ranked[0]?.coverage ?? 1) - (terms.length >= 4 ? 1 : 0));
  return ranked.filter(row => row.coverage >= cutoff);
}

function make(tag, label, name) {
  const element = document.createElement(tag);
  if (label) element.textContent = label;
  if (name) element.className = name;
  return element;
}

function excerpt(item, query) {
  const terms = tokenize(query).filter(term => !stop.has(term));
  const hasTerms = line => terms.some(term => tokenize(line).includes(term));
  const text = item.category === 'quick' || hasTerms(item.introduction)
    ? item.introduction
    : item.paragraphs.find(hasTerms) || item.introduction;
  return text.length > 310 ? text.slice(0, 306).trimEnd() + '…' : text;
}

const codeObserver = window.Prism && 'IntersectionObserver' in window
  ? new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (!isIntersecting) continue;
        window.Prism.highlightElement(target);
        codeObserver.unobserve(target);
      }
    }, {rootMargin:'160px'})
  : null;

let codeNumber = 0;

function codeBlock(pre) {
  const code = pre.querySelector('code');
  const source = code.textContent;
  const panel = make('div', '', 'code-panel');
  const toolbar = make('div', '', 'code-toolbar');
  const actions = make('div', '', 'code-actions');
  const notice = make('span', '', 'copy-notice');
  notice.setAttribute('role', 'status');
  const label = make('span', 'Python', 'code-language');
  const wrap = make('button', 'Перенос строк', 'code-wrap');
  const copy = make('button', 'Копировать', 'copy-code');
  copy.type = wrap.type = 'button';
  copy.setAttribute('aria-label', 'Копировать код Python');
  const id = 'code-block-' + ++codeNumber;
  pre.id = id;
  pre.tabIndex = 0;
  pre.setAttribute('role', 'region');
  pre.setAttribute('aria-label', 'Код Python');
  wrap.setAttribute('aria-controls', id);

  function setWrap(enabled) {
    pre.classList.toggle('is-wrapped', enabled);
    wrap.setAttribute('aria-pressed', String(enabled));
  }

  setWrap(matchMedia('(max-width: 600px)').matches);
  wrap.addEventListener('click', () => setWrap(!pre.classList.contains('is-wrapped')));
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(source);
      notice.textContent = 'Скопировано';
    } catch {
      const selection = window.getSelection();
      if (!selection) {
        notice.textContent = 'Выдели код вручную для копирования.';
        return;
      }
      const range = document.createRange();
      range.selectNodeContents(code);
      selection.removeAllRanges();
      selection.addRange(range);
      notice.textContent = 'Код выделен. Нажми Ctrl+C или ⌘C.';
    }
  });
  actions.append(wrap, copy);
  toolbar.append(label, actions);
  pre.replaceWith(panel);
  panel.append(toolbar, pre, notice);
  if (codeObserver) {
    codeObserver.observe(code);
  } else {
    window.Prism?.highlightElement(code);
  }
  return panel;
}

function codePreview(item) {
  const sample = make('details', '', 'result-code');
  const code = make('code', item.code.textContent, 'language-python');
  const pre = make('pre');
  pre.append(code);
  sample.append(make('summary', 'Пример кода'), pre);
  codeBlock(pre);
  return sample;
}

function render() {
  const query = input.value.trim();
  results.hidden = !query;
  hits.querySelectorAll('pre code').forEach(code => codeObserver?.unobserve(code));
  hits.replaceChildren();
  more.hidden = true;
  if (!query) {
    status.textContent = '';
    return;
  }
  const exact = rank(query, scope.value);
  const fuzzy = !exact.length;
  const ranked = fuzzy ? rank(query, scope.value, true) : exact;
  if (!ranked.length) {
    status.textContent = scope.value === 'all'
      ? 'Совпадений нет. Попробуй короткий запрос, например merge или «строки без пары».'
      : 'В этом разделе совпадений нет. Выбери «Везде», чтобы искать по всему сайту.';
    return;
  }
  status.textContent = (fuzzy ? 'Близкие совпадения. ' : '') +
    'Показано ' + Math.min(ranked.length, visible) + ' из ' + ranked.length + '.';
  for (const {item} of ranked.slice(0, visible)) {
    const row = make('li', '', 'result-item');
    const link = make('a', item.title);
    link.href = '#' + item.entry.id;
    row.append(make('small', [categories[item.category], item.context].filter(Boolean).join(' · '), 'result-meta'), link);
    const text = excerpt(item, query);
    if (text) row.append(make('p', text));
    if (item.code) row.append(codePreview(item));
    hits.append(row);
  }
  more.hidden = ranked.length <= visible;
}

const faqGroups = [...document.querySelectorAll('[data-faq-topic]')];

function selectFaqTopic(topic) {
  const selected = faqGroups.find(group => group.dataset.faqTopic === topic);
  if (!selected) return;
  for (const group of faqGroups) group.hidden = group !== selected;
  for (const link of document.querySelectorAll('[data-faq-link]')) {
    if (link.dataset.faqLink === topic) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
  const status = document.getElementById('faq-status');
  const count = selected.querySelectorAll('.faq-question').length;
  const noun = {one: 'вопрос', few: 'вопроса', many: 'вопросов', other: 'вопроса'}[new Intl.PluralRules('ru').select(count)];
  if (status) status.textContent = selected.dataset.faqLabel + ' · ' + count + ' ' + noun + '. Выбери нужный.';
}

function reveal(hash) {
  const id = hash.slice(1);
  const node = document.getElementById(id);
  if (!node) return null;
  const faqGroup = node.closest('[data-faq-topic]');
  if (faqGroup) selectFaqTopic(faqGroup.dataset.faqTopic);
  let ancestor = node;
  while (ancestor) {
    if (ancestor.matches('details')) ancestor.open = true;
    ancestor = ancestor.parentElement;
  }
  return node.matches('[data-faq-topic]') ? document.getElementById('faq') : node;
}

function resetPage() {
  visible = batchSize;
  render();
}

input.addEventListener('input', resetPage);
input.addEventListener('search', resetPage);
scope.addEventListener('change', resetPage);
more.addEventListener('click', () => {
  const next = hits.children.length;
  visible += batchSize;
  render();
  hits.children[next]?.querySelector('a').focus();
});
input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && hits.firstElementChild) {
    event.preventDefault();
    hits.querySelector('a').focus();
  }
  if (event.key === 'Escape') {
    input.value = '';
    resetPage();
  }
});
document.addEventListener('keydown', event => {
  if (event.key !== '/' || event.metaKey || event.ctrlKey || event.altKey || event.defaultPrevented ||
      event.target.closest('input, textarea, select, [contenteditable]')) return;
  event.preventDefault();
  input.focus();
});
document.addEventListener('click', event => {
  const anchor = event.target.closest('a[href^="#"]');
  if (anchor?.matches('[data-faq-link]')) {
    event.preventDefault();
    reveal(anchor.hash);
    if (location.hash !== anchor.hash) history.pushState(null, '', anchor.hash);
    document.getElementById('faq').scrollIntoView();
    return;
  }
  if (anchor) reveal(anchor.hash);
  const example = event.target.closest('[data-query]');
  if (example) {
    input.value = example.dataset.query;
    scope.value = 'all';
    resetPage();
    input.focus();
  }
});
window.addEventListener('hashchange', () => reveal(location.hash)?.scrollIntoView());
selectFaqTopic('api');
requestAnimationFrame(() => reveal(location.hash)?.scrollIntoView());
getIndex();
document.querySelectorAll('pre > code.language-python').forEach(code => codeBlock(code.parentElement));
input.value = new URLSearchParams(location.search).get('q')?.slice(0, 160) || '';
document.querySelector('.search').hidden = false;
render();
