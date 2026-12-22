(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const sites = all('.site');
  const topics = all('[data-category]');
  const routes = all('a[data-local]');
  const area = $('district');
  const query = $('q');
  const heading = $('results-heading');
  const summary = $('result-summary');
  const defaultHeading = heading.textContent;
  const defaultSummary = summary.textContent;
  const titleOf = site => site.querySelector('h3').textContent;
  const storageKey = 'ads-sl-sri-lanka-guide.favourites.v1';
  let savedOnly = false;
  let saved = new Set();
  try {
    const previous = JSON.parse(localStorage.getItem(storageKey));
    if (Array.isArray(previous)) saved = new Set(sites.map(s => s.dataset.key).filter(k => previous.includes(k)));
  } catch { /* Bookmarks stay in memory when storage is unavailable. */ }

  function menu(open) {
    $('toggle').setAttribute('aria-expanded', String(open));
    $('toggle').setAttribute('aria-label', open ? 'Hide navigation' : 'Show navigation');
    $('menu').classList.toggle('open', open);
  }
  $('toggle').onclick = () => menu(!$('menu').classList.contains('open'));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && $('menu').classList.contains('open')) {
      menu(false);
      $('toggle').focus();
    }
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('#toggle')) menu(false);
  });
  document.addEventListener('focusin', e => {
    if (!e.target.closest('#toggle,#menu')) menu(false);
  });

  function refreshStars() {
    $('saved-count').textContent = String(saved.size);
    for (const site of sites) {
      const on = saved.has(site.dataset.key);
      const btn = site.querySelector('.star');
      btn.setAttribute('aria-pressed', String(on));
      btn.title = (on ? 'Remove from saved sites, ' : 'Save ') + titleOf(site);
      btn.setAttribute('aria-label', btn.title);
    }
  }
  for (const site of sites) {
    site.querySelector('.star').onclick = () => {
      const key = site.dataset.key;
      if (!saved.delete(key)) saved.add(key);
      let note = titleOf(site) + (saved.has(key) ? ' saved.' : ' removed.');
      try { localStorage.setItem(storageKey, JSON.stringify([...saved])); }
      catch { note += ' Bookmarks last only until this tab reloads.'; }
      refreshStars();
      $('live').textContent = note;
      if (savedOnly) render({ onlySaved: true });
    };
  }

  const patterns = {
    jobs: /\b(jobs?|hiring|work|vacanc(y|ies)|careers?|recruitment|internships?|employ(ee|er|ment)|driver|nurse|developer|accountant|teacher|assistant)\b|රැකියා|வேலை/i,
    vehicles: /\b(vehicles?|cars?|bus(es)?|jeeps?|suvs?|scooters?|tuk[ -]?tuks?|vans?|auto(mobile)?s?|lorr(y|ies)|motorcycles?|three[ -]?wheelers?|bikes?|honda|suzuki|toyota|bajaj|trucks?)\b|වාහන|வாகன/i,
    electronics: /\b(electronics?|iphones?|phones?|mobiles?|laptops?|computers?|ipads?|tablets?|samsung|tv|televisions?|cameras?|gaming|ps5|macbooks?|android)\b|දුරකථන|தொலைபேசி/i,
    home: /\b(furniture|dining|sofas?|tables?|beds?|chairs?|kitchen|living|cabinets?|couches|wardrobes?|mattress(es)?|fridges?|appliances?|wash(ing|er))\b|ගෘහ භාණ්ඩ|தளபாட/i,
    services: /\b(services?|repairs?|tuition|classes|courses?|tutors?|personal|spas?|massage|salons?|clean(ers?|ing)|plumb(ers?|ing)|electricians?|lessons?|photograph(er|y))\b|සේවා|சேவை/i,
    property: /\b(propert(y|ies)|homes?|houses?|rents?|rentals?|lease|land|flats?|annex(e|es)?|apartments?|rooms?|board(ing)?|hostels?|acres?|plots?|condos?|real estate)\b|නිවාස|කුලියට|ඉඩම්|வீடு|வாடகை/i
  };
  const districts = Array.from(area.options).filter(o => o.value).map(o => ({
    name: o.value, towns: o.dataset.alias.split('|')
  }));
  const regexPlace = name => new RegExp('\\b' + name.replace(/[- ]/g, '[- ]?') + '\\b','i');
  function searchRegion(text) {
    const district = districts.find(d => regexPlace(d.name).test(text));
    return district || districts.find(d => d.towns.some(t => regexPlace(t).test(text)));
  }
  function namedSite(text) {
    const normal = text.toLowerCase().replace(/[. -]/g,'');
    if (['adssl','slads','adsslcom','adsslcomlk'].includes(normal)) return 'adssl';
    return sites.find(s => titleOf(s).toLowerCase().replace(/[. -]/g,'') === normal)?.dataset.key;
  }

  function plan(text, loc, recognized, conflict) {
    $('copied').textContent = '';
    $('plan').hidden = !(text || loc);
    const phrase = [text || 'Classified ads'];
    if (loc && !recognized) phrase.push(loc.name);
    if (!loc && !/\bsri lanka\b/i.test(text)) phrase.push('Sri Lanka');
    $('phrase').textContent = phrase.join(' ');
    $('plan-title').textContent = 'Search idea';
    if (conflict) {
      $('where').textContent = 'Your text suggests ' + recognized.name + ', but you chose ' + loc.name + '. Check which district you want before searching.';
    } else if (loc) {
      $('where').textContent = 'On your chosen site, filter by ' + loc.name + ' district. ' +
        (recognized ? 'Remove the town to broaden your search.' : 'Narrow the search with a town such as ' + loc.towns[0] + ' or ' + loc.towns[1] + '.');
    } else {
      $('where').textContent = 'Try this phrase in a search engine, or use the item name and select a location on a site below.';
    }
    const route = !conflict && !$('site-adssl').hidden && routes.find(a => a.dataset.local === loc?.name);
    $('local').hidden = !route;
    if (route) {
      $('local').href = route.href;
      $('local').firstChild.nodeValue = 'Ads SL in ' + loc.name + ' ';
    } else $('local').removeAttribute('href');
  }

  function render({ category, onlySaved = false, reset = false } = {}) {
    if (onlySaved || reset) {
      query.value = '';
      area.value = '';
    }
    savedOnly = onlySaved;
    const text = query.value.trim().replace(/\s+/g, ' ');
    const recognized = searchRegion(text);
    const loc = districts.find(d => d.name === area.value) || recognized;
    const conflict = recognized && loc !== recognized;
    const siteKey = namedSite(text);
    const key = category || (!siteKey && Object.keys(patterns).find(k => patterns[k].test(text)));
    const topic = topics.find(c => c.dataset.category === key);
    const best = topic?.hash.slice(1);
    const general = text && !key && !siteKey && !recognized && !/^(classifieds?|ads?|sri lanka|lanka ads|sri lanka ads|all sites)$/i.test(text);
    const grid = document.querySelector('.sitegrid');
    const ordered = best ? [...sites.filter(s => s.id === best), ...sites.filter(s => s.id !== best)] : sites;
    let n = 0;
    for (const site of ordered) {
      const id = site.dataset.key;
      const show = onlySaved ? saved.has(id) : siteKey ? id === siteKey :
        topic ? site.dataset.tags.split(' ').includes(key) : general ? ['ikman','patpat'].includes(id) : true;
      site.hidden = !show;
      grid.appendChild(site);
      if (show) n++;
    }
    for (const c of topics) {
      if (c === topic) c.setAttribute('aria-current', 'true');
      else c.removeAttribute('aria-current');
    }
    $('saved').setAttribute('aria-pressed', String(onlySaved));
    $('clear').hidden = !(onlySaved || text || loc);
    $('clear').firstChild.nodeValue = onlySaved ? 'All sites ' : 'Clear filters ';
    heading.textContent = onlySaved ? 'Saved sites' : topic ? topic.querySelector('span').textContent + ' sites' :
      siteKey ? 'Site match' : loc ? 'Search in ' + loc.name : general ? 'General directories' : defaultHeading;
    summary.textContent = onlySaved ? (n ? 'Sites you bookmarked on this device.' : 'No saved sites yet. Choose All sites and tap the bookmark on a site you want to keep.') :
      general ? 'No exact category match. Try a broader marketplace below or search by item type.' :
      text || loc ? n + (n === 1 ? ' site to try.' : ' sites to compare.') + ' Open a site to check current listings and availability.' : defaultSummary;
    plan(siteKey && !loc ? '' : text, loc, recognized, conflict);
    heading.focus({ preventScroll: true });
    $('directory').scrollIntoView();
  }

  $('finder').onsubmit = e => { e.preventDefault(); render(); };
  $('saved').onclick = () => render({ onlySaved: !savedOnly, reset: savedOnly });
  $('clear').onclick = () => render({ reset: true });
  function activate(link, handler) {
    link.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
      e.preventDefault();
      handler();
    });
  }
  activate($('view-all'), () => render({ reset: true }));
  for (const item of topics) activate(item, () => {
    query.value = item.dataset.query;
    render({ category: item.dataset.category });
  });
  for (const item of all('[data-term]')) item.onclick = () => {
    query.value = item.dataset.term;
    render();
  };
  for (const example of all('[data-example]')) activate(example, () => {
    query.value = example.dataset.example;
    area.value = '';
    render();
  });
  for (const link of all('[data-district]')) activate(link, () => {
    area.value = link.dataset.district;
    render();
  });
  $('copy').onclick = async () => {
    try {
      await navigator.clipboard.writeText($('phrase').textContent);
      $('copied').textContent = 'Copied';
    } catch {
      const selection = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents($('phrase'));
      selection.removeAllRanges();
      selection.addRange(range);
      $('copied').textContent = 'Select Copy on your device';
    }
  };
  refreshStars();
  document.documentElement.classList.add('ready');
})();
