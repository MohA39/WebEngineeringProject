/*
 * Movie list and search with genre chips and pagination.
 * Filters come from the URL and combine; page size is six; page links keep the active filters.
 */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;
  const form = qs('#search-form');
  const grid = qs('#movie-grid');
  const countEl = qs('#result-count');
  const emptyState = qs('#empty-state');
  const heading = qs('#list-heading');
  const genreSelect = qs('#search-genre');
  const chips = qs('#genre-chips');
  const pagination = qs('#movie-pagination');
  const PAGE_SIZE = 6;

  Movies.fillGenreSelect(genreSelect);
  const PARAMS = { id: 'id', title: 'title', genre: 'genre', year: 'release_year', director: 'director' };
  const filters = {};
  Object.keys(PARAMS).forEach((key) => { filters[key] = (Utils.getParam(PARAMS[key]) || '').trim(); });
  qs('#search-id').value = /^\d+$/.test(filters.id) ? filters.id : '';
  qs('#search-title').value = filters.title;
  qs('#search-year').value = /^\d+$/.test(filters.year) ? filters.year : '';
  qs('#search-director').value = filters.director;
  const matchingOption = Array.from(genreSelect.options).find((o) => Utils.normalize(o.value) === Utils.normalize(filters.genre));
  genreSelect.value = matchingOption ? matchingOption.value : '';
  const isFiltered = Object.values(filters).some((value) => value !== '');
  const rawPage = Utils.getParam('page') || '1';
  const requestedPage = /^\d+$/.test(rawPage) ? Math.max(1, Number(rawPage)) : 1;

  function urlWith(changes) {
    const target = new URL(window.location.href);
    Object.keys(changes).forEach((key) => {
      if (changes[key] === '' || changes[key] === null) target.searchParams.delete(key);
      else target.searchParams.set(key, changes[key]);
    });
    return target.href;
  }

  function renderChips() {
    if (!chips) return;
    clear(chips);
    const values = ['', ...Movies.GENRES];
    values.forEach((genre) => {
      const selected = Utils.normalize(filters.genre) === Utils.normalize(genre);
      chips.appendChild(h('a', {
        href: urlWith({ genre, page: null }),
        class: 'genre-chip' + (selected ? ' genre-chip--active' : ''),
        'aria-current': selected ? 'true' : false
      }, genre || 'All genres'));
    });
  }

  function createCard(movie) {
    const detailsUrl = Utils.url('movies/movie-details.html?id=' + movie.id);
    const { average } = Movies.averageRating(movie.id);
    return h('div', { class: 'movie-card' },
      h('a', { href: detailsUrl }, Movies.posterElement(movie)),
      h('div', { class: 'movie-card__body' },
        h('span', { class: Movies.tagClass(movie.genre) }, movie.genre),
        h('h3', null, movie.title),
        h('p', { class: 'movie-card__meta' }, movie.releaseYear + ' · ' + movie.genre),
        h('p', null, Utils.truncate(movie.description, 110)),
        h('p', null, h('strong', null, 'Director: '), movie.director),
        h('p', { class: 'movie-card__rating' },
          average === null ? null : h('span', { class: 'stars' }, Utils.stars(average)),
          average === null ? '' : ' ', Movies.ratingText(movie.id)),
        h('a', { class: 'btn btn--small', href: detailsUrl }, 'See details')));
  }

  function render(results) {
    const totalPages = Math.max(1, Math.ceil(results.length / PAGE_SIZE));
    const page = Math.min(requestedPage, totalPages);
    const start = (page - 1) * PAGE_SIZE;
    const visible = results.slice(start, start + PAGE_SIZE);
    clear(grid);
    visible.forEach((movie) => grid.appendChild(createCard(movie)));
    const allCount = DB.getAll('movies').length;
    if (!results.length) countEl.textContent = isFiltered ? 'No movies match your search.' : 'There are no movies yet.';
    else countEl.textContent = 'Showing ' + (start + 1) + '–' + (start + visible.length) +
      ' of ' + results.length + ' movies' + (isFiltered ? ' (from ' + allCount + ' total).' : '.');
    emptyState.hidden = results.length > 0;
    grid.hidden = results.length === 0;
    const onlyGenre = filters.genre !== '' && Object.keys(filters).every((key) => key === 'genre' || filters[key] === '');
    if (heading && onlyGenre && matchingOption) heading.textContent = matchingOption.value + ' movies';
    else if (heading && isFiltered) heading.textContent = 'Search results';
    if (!pagination) return;
    clear(pagination);
    pagination.hidden = results.length === 0 || totalPages < 2;
    if (pagination.hidden) return;
    if (page > 1) pagination.appendChild(h('a', { class: 'btn btn--small btn--light', href: urlWith({ page: page - 1 }) }, '← Previous'));
    for (let n = 1; n <= totalPages; n++) {
      pagination.appendChild(h('a', {
        class: 'page-number' + (n === page ? ' page-number--current' : ''),
        href: urlWith({ page: n === 1 ? null : n }), 'aria-current': n === page ? 'page' : false
      }, n));
    }
    if (page < totalPages) pagination.appendChild(h('a', { class: 'btn btn--small btn--light', href: urlWith({ page: page + 1 }) }, 'Next →'));
    pagination.appendChild(h('span', { class: 'page-label' }, 'Page ' + page + ' of ' + totalPages));
  }
  renderChips();
  render(Movies.search(filters));
})();
