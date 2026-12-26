/* Release Freshener - index page behaviour. No dependencies, no build step. */
(function () {
  'use strict';

  var LS = {
    theme: 'rf-theme',
    view: 'rf-view',
    stars: 'rf-stars',
    visit: 'rf-last-visit'
  };

  function read(key, fallback) {
    try { var v = localStorage.getItem(key); return v === null ? fallback : v; }
    catch (e) { return fallback; }
  }
  function write(key, value) {
    try { localStorage.setItem(key, value); } catch (e) { /* private mode */ }
  }

  /* ------------------------------------------------------------ theme */
  function currentTheme() {
    if (document.documentElement.dataset.theme) return document.documentElement.dataset.theme;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  var themeToggle = document.getElementById('theme-toggle');
  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      var next = currentTheme() === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = next;
      write(LS.theme, next);
    });
  }

  /* --------------------------------------------------------- favourites */
  function loadStars() {
    try { return new Set(JSON.parse(read(LS.stars, '[]'))); }
    catch (e) { return new Set(); }
  }
  var stars = loadStars();
  function saveStars() { write(LS.stars, JSON.stringify(Array.from(stars))); }

  var list = document.getElementById('release-list');
  if (!list) return;

  var cards = Array.prototype.slice.call(list.querySelectorAll('.card'));
  var separators = Array.prototype.slice.call(list.querySelectorAll('.timeline-separator'));
  var searchInput = document.getElementById('search');
  var sortSelect = document.getElementById('sort');
  var countEl = document.getElementById('result-count');
  var noResults = document.getElementById('no-results');
  var filterButtons = Array.prototype.slice.call(document.querySelectorAll('[data-filter]'));
  var viewButtons = Array.prototype.slice.call(document.querySelectorAll('[data-view]'));

  var state = {
    query: '',
    filters: new Set(),
    sort: 'date',
    view: read(LS.view, 'cards')
  };

  /* ------------------------------------------------ new-since-last-visit */
  var lastVisit = read(LS.visit, '');
  if (lastVisit) {
    cards.forEach(function (card) {
      if ((card.dataset.firstSeen || '') > lastVisit) {
        var badge = card.querySelector('.chip-new');
        if (badge) badge.hidden = false;
      }
    });
  }
  write(LS.visit, new Date().toISOString().replace(/\.\d+Z$/, 'Z'));

  /* ------------------------------------------------------------- stars */
  function paintStars() {
    cards.forEach(function (card) {
      var button = card.querySelector('[data-star]');
      if (button) button.classList.toggle('is-starred', stars.has(button.dataset.star));
    });
  }
  list.addEventListener('click', function (event) {
    var button = event.target.closest('[data-star]');
    if (!button) return;
    event.preventDefault();
    var id = button.dataset.star;
    if (stars.has(id)) { stars.delete(id); } else { stars.add(id); }
    saveStars();
    paintStars();
    apply();
  });

  /* ------------------------------------------------------------ filters */
  var sevenDaysAgo = new Date(Date.now() - 7 * 864e5).toISOString();

  function matches(card) {
    if (state.query) {
      var haystack = (card.dataset.search || '') + ' ' + (card.dataset.sourceName || '').toLowerCase();
      var terms = state.query.split(/\s+/);
      for (var i = 0; i < terms.length; i++) {
        if (haystack.indexOf(terms[i]) === -1) return false;
      }
    }
    var flags = ' ' + (card.dataset.flags || '') + ' ';
    if (state.filters.has('breaking') && flags.indexOf(' breaking ') === -1) return false;
    if (state.filters.has('security') && flags.indexOf(' security ') === -1) return false;
    if (state.filters.has('major') && flags.indexOf(' major ') === -1) return false;
    if (state.filters.has('recent') && (card.dataset.date || '') < sevenDaysAgo) return false;
    if (state.filters.has('starred') && !stars.has(card.dataset.source)) return false;
    return true;
  }

  var RISK_WEIGHT = { high: 0, medium: 1, low: 2 };

  function sortCards() {
    var sorted = cards.slice();
    if (state.sort === 'risk') {
      sorted.sort(function (a, b) {
        var d = RISK_WEIGHT[a.dataset.risk] - RISK_WEIGHT[b.dataset.risk];
        return d !== 0 ? d : (b.dataset.date > a.dataset.date ? 1 : -1);
      });
    } else if (state.sort === 'vendor') {
      sorted.sort(function (a, b) {
        var d = a.dataset.vendor.localeCompare(b.dataset.vendor);
        return d !== 0 ? d : (b.dataset.date > a.dataset.date ? 1 : -1);
      });
    } else {
      sorted.sort(function (a, b) { return b.dataset.date > a.dataset.date ? 1 : -1; });
    }
    // Starred sources always float to the top, whatever the sort.
    sorted.sort(function (a, b) {
      return (stars.has(b.dataset.source) ? 1 : 0) - (stars.has(a.dataset.source) ? 1 : 0);
    });
    if (state.sort === 'date' && state.view === 'timeline' && !stars.size) return; // keep separators in place
    var fragment = document.createDocumentFragment();
    sorted.forEach(function (card) { fragment.appendChild(card); });
    list.appendChild(fragment);
  }

  function updateSeparators(groupingActive) {
    separators.forEach(function (separator) {
      if (!groupingActive) { separator.hidden = true; return; }
      var node = separator.nextElementSibling;
      var visible = false;
      while (node && !node.classList.contains('timeline-separator')) {
        if (node.classList.contains('card') && !node.hidden) { visible = true; break; }
        node = node.nextElementSibling;
      }
      separator.hidden = !visible;
    });
  }

  function apply() {
    var shown = 0;
    cards.forEach(function (card) {
      var ok = matches(card);
      card.hidden = !ok;
      if (ok) shown++;
    });
    sortCards();
    var grouping = state.view === 'timeline' && state.sort === 'date' && stars.size === 0;
    updateSeparators(grouping);

    if (countEl) {
      countEl.textContent = shown === cards.length
        ? shown + ' releases'
        : shown + ' of ' + cards.length + ' releases';
    }
    if (noResults) noResults.hidden = shown !== 0;
    syncUrl();
  }

  function syncUrl() {
    if (!window.history.replaceState) return;
    var params = new URLSearchParams();
    if (state.query) params.set('q', state.query);
    if (state.filters.size) params.set('f', Array.from(state.filters).join(','));
    if (state.sort !== 'date') params.set('sort', state.sort);
    if (state.view !== 'cards') params.set('view', state.view);
    var qs = params.toString();
    window.history.replaceState(null, '', qs ? '?' + qs : window.location.pathname);
  }

  function setView(view) {
    state.view = view;
    list.className = 'release-list view-' + view;
    viewButtons.forEach(function (button) {
      button.classList.toggle('is-active', button.dataset.view === view);
    });
    write(LS.view, view);
  }

  /* ------------------------------------------------------------ wiring */
  if (searchInput) {
    var debounce;
    searchInput.addEventListener('input', function () {
      clearTimeout(debounce);
      debounce = setTimeout(function () {
        state.query = searchInput.value.trim().toLowerCase();
        apply();
      }, 120);
    });
  }
  filterButtons.forEach(function (button) {
    button.addEventListener('click', function () {
      var name = button.dataset.filter;
      if (state.filters.has(name)) { state.filters.delete(name); } else { state.filters.add(name); }
      button.classList.toggle('is-on', state.filters.has(name));
      apply();
    });
  });
  viewButtons.forEach(function (button) {
    button.addEventListener('click', function () { setView(button.dataset.view); apply(); });
  });
  if (sortSelect) {
    sortSelect.addEventListener('change', function () { state.sort = sortSelect.value; apply(); });
  }

  document.addEventListener('keydown', function (event) {
    if (event.target.matches('input, textarea, select')) {
      if (event.key === 'Escape') { event.target.blur(); }
      return;
    }
    if (event.key === '/') { event.preventDefault(); if (searchInput) searchInput.focus(); }
    if (event.key === 'j' || event.key === 'k') {
      var visible = cards.filter(function (c) { return !c.hidden; });
      if (!visible.length) return;
      var current = document.activeElement.closest ? document.activeElement.closest('.card') : null;
      var index = current ? visible.indexOf(current) : -1;
      var next = event.key === 'j' ? Math.min(index + 1, visible.length - 1) : Math.max(index - 1, 0);
      var link = visible[next].querySelector('.card-heading a');
      if (link) { link.focus(); visible[next].scrollIntoView({ block: 'center' }); }
    }
  });

  /* ------------------------------------------------------- initial state */
  (function restore() {
    var params = new URLSearchParams(window.location.search);
    if (params.get('q') && searchInput) {
      state.query = params.get('q').toLowerCase();
      searchInput.value = params.get('q');
    }
    (params.get('f') || '').split(',').filter(Boolean).forEach(function (name) {
      state.filters.add(name);
      var button = document.querySelector('[data-filter="' + name + '"]');
      if (button) button.classList.add('is-on');
    });
    if (params.get('sort') && sortSelect) {
      state.sort = params.get('sort');
      sortSelect.value = state.sort;
    }
    if (['cards', 'table', 'timeline'].indexOf(params.get('view')) !== -1) {
      state.view = params.get('view');
    }
  })();

  setView(state.view);
  paintStars();
  apply();
})();
