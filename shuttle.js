(() => {
  'use strict';
  const input = document.querySelector('#shuttle-search');
  const clear = document.querySelector('#shuttle-search-clear');
  const status = document.querySelector('#shuttle-route-status');
  const cards = [...document.querySelectorAll('[data-shuttle-route]')];
  const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const routes = cards.map(card => ({card, text:normalize(`${card.textContent} ${card.dataset.search || ''}`)}));

  function filterRoutes() {
    const tokens = normalize(input.value).split(/\s+/).filter(Boolean);
    let morning = 0, returning = 0;
    for (const {card, text} of routes) {
      card.hidden = !tokens.every(token => text.includes(token));
      if (!card.hidden) {
        if (card.dataset.shuttleRoute === 'morning') morning++;
        else returning++;
      }
    }
    clear.hidden = !input.value;
    document.querySelector('[data-empty-for="morning"]').hidden = morning > 0;
    document.querySelector('[data-empty-for="return"]').hidden = returning > 0;
    status.textContent = `${morning} morning ${morning === 1 ? 'route' : 'routes'} · ${returning} return ${returning === 1 ? 'line' : 'lines'}${tokens.length ? ' match your search' : ''}`;
  }

  input.addEventListener('input', filterRoutes);
  clear.addEventListener('click', () => {
    input.value = '';
    filterRoutes();
    input.focus();
  });
  input.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      input.value = '';
      filterRoutes();
    }
  });
  document.querySelector('#shuttle-search-tools').hidden = false;
  filterRoutes();
})();
