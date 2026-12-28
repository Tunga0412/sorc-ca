// The map exports are generated separately. Check the rendered tool in its own document.
(() => {
  'use strict';
  const frame = document.querySelector('#explore iframe');
  const panel = document.getElementById('map-progress');
  if (!frame || !panel) return;
  const text = panel.querySelector('[role="status"]');
  const retry = panel.querySelector('button');
  const archive = panel.querySelector('[data-archive]');
  const tools = {
    'sorctracks_tool.html': 'SORCTracks',
    'sorctracks_live.html': 'SORCTracks Live',
    'sorcshortages_tool.html': 'SORCShortages'
  };
  const visited = new WeakSet();
  let target = frame.getAttribute('src');
  let generation = 0, slowTimer, failureTimer, observer;

  function stop() {
    clearTimeout(slowTimer);
    clearTimeout(failureTimer);
    observer?.disconnect();
    observer = null;
  }

  function message(state, label) {
    panel.dataset.state = state;
    text.textContent = label;
    retry.hidden = state === 'loading';
    archive.hidden = retry.hidden || target !== 'sorctracks_live.html';
    panel.hidden = false;
  }

  function fail() {
    stop();
    frame.removeAttribute('aria-busy');
    message('error', 'Couldn’t load ' + tools[target] + '.');
  }

  function begin(name) {
    stop();
    ++generation;
    target = name;
    frame.inert = true;
    frame.setAttribute('aria-busy', 'true');
    message('loading', 'Loading ' + tools[target] + '…');
    slowTimer = setTimeout(() => message('slow', 'Still loading ' + tools[target] + '…'), 15000);
    // A slow download can still complete. Never reveal a blank frame on a timer.
    failureTimer = setTimeout(() => {
      message('error', tools[target] + ' is taking longer than expected.');
    }, 90000);
  }

  function navigate(name) {
    begin(name);
    frame.src = name;
  }
  retry.addEventListener('click', () => navigate(target));
  archive.addEventListener('click', () => navigate('sorctracks_tool.html'));

  function bind(doc) {
    if (visited.has(doc)) return;
    visited.add(doc);
    doc.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey ||
          event.metaKey || event.altKey || event.shiftKey) return;
      const link = event.target.closest('.sorc-mode-switch a');
      const next = link?.getAttribute('href');
      if (Object.hasOwn(tools, next)) begin(next);
    });
    doc.defaultView.addEventListener('pagehide', () => {
      if (panel.hidden) begin(target);
    });
    doc.defaultView.addEventListener('pageshow', event => {
      if (event.persisted) loaded();
    });
  }

  function loaded() {
    const doc = frame.contentDocument;
    if (!doc) return fail();
    if (doc.URL === 'about:blank') return;
    const name = new URL(doc.URL).pathname.split('/').pop();
    if (!Object.hasOwn(tools, name)) return fail();
    if (panel.hidden || name !== target) begin(name);
    bind(doc);
    const ticket = generation;
    const isCurrent = () => ticket === generation && frame.contentDocument === doc;
    const find = s => doc.querySelector(s);
    const content = s => find(s)?.textContent.trim();
    const reports = name === 'sorcshortages_tool.html';
    const live = name === 'sorctracks_live.html';
    if (!find(reports ? '#report-body' : '#map')) return fail();

    function check() {
      if (!isCurrent()) return;
      if (reports) {
        if (find('#data-error:not([hidden])')) return fail();
        // The fallback JSON can arrive after the browser fires iframe.onload.
        if (!content('#result-range') || !find('#report-body tr, #empty:not([hidden])')) return;
      } else if (live) {
        if (!find('#map.leaflet-container')) return fail();
        if (!content('#resultCount') || !find('#list > *')) return;
      } else {
        // The archive supports searchable records even without the map library.
        if (!find('#map.leaflet-container, #map .runtime-fallback')) return fail();
        if (!find('#yearSelect') || !find('#summaryStats strong') || !find('#sidebar #siteSearch')) return;
      }
      stop();
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (!isCurrent()) return;
        const moveFocus = panel.contains(document.activeElement);
        frame.inert = false;
        frame.removeAttribute('aria-busy');
        panel.hidden = true;
        if (moveFocus) frame.focus({preventScroll:true});
      }));
    }

    observer?.disconnect();
    observer = new MutationObserver(check);
    observer.observe(doc.body, {childList:true, subtree:true, attributes:true, attributeFilter:['hidden']});
    check();
  }

  begin(target);
  frame.addEventListener('load', loaded);
  if (frame.contentDocument?.readyState === 'complete') loaded();
})();
