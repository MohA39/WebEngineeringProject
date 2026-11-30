/*
 * movies-list.js - used by movies.html and search-results.html.
 * Reads the filters from the URL (the search form submits with GET), shows the matching movies,
 * the result count, the empty state, and keeps the form filled in. Filters combine.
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

  Movies.fillGenreSelect(genreSelect);

  // URL parameter names match the form field names.
  const PARAMS = { id: 'id', title: 'title', genre: 'genre', year: 'release_year', director: 'director' };
  const filters = {};
  Object.keys(PARAMS).forEach((key) => { filters[key] = (Utils.getParam(PARAMS[key]) || '').trim(); });

  // keep the form filled in
  qs('#search-id').value = /^\d+$/.test(filters.id) ? filters.id : '';
  qs('#search-title').value = filters.title;
  qs('#search-year').value = /^\d+$/.test(filters.year) ? filters.year : '';
  qs('#search-director').value = filters.director;
  const matchingOption = Array.from(genreSelect.options).find((o) => Utils.normalize(o.value) === Utils.normalize(filters.genre));
  genreSelect.value = matchingOption ? matchingOption.value : '';

  const isFiltered = Object.keys(filters).some((key) => filters[key] !== '');

  function createCard(movie) {
    const detailsUrl = Utils.url('movies/movie-details.html?id=' + movie.id);
    const { average } = Movies.averageRating(movie.id);
    return h('div', { class: 'movie-card' },
      h('a', { href: detailsUrl }, Movies.posterElement(movie)),
      h('div', { class: 'movie-card__body' },
        h('span', { class: Movies.tagClass(movie.genre) }, movie.genre),
        h('h3', null, movie.title),
        h('p', { class: 'movie-card__meta' }, movie.releaseYear + ' \u00B7 ' + movie.genre),
        h('p', null, Utils.truncate(movie.description, 110)),
        h('p', null, h('strong', null, 'Director: '), movie.director),
        h('p', { class: 'movie-card__rating' },
          average === null ? null : h('span', { class: 'stars' }, Utils.stars(average)),
          average === null ? '' : ' ',
          Movies.ratingText(movie.id)),
        h('a', { class: 'btn btn--small', href: detailsUrl }, 'See details')
      )
    );
  }

  function render(results) {
    clear(grid);
    results.forEach((movie) => grid.appendChild(createCard(movie)));   // pagination can slice `results` here

    const total = DB.getAll('movies').length;
    if (results.length === 0) {
      countEl.textContent = isFiltered ? 'No movies match your search.' : 'There are no movies yet.';
    } else if (isFiltered) {
      countEl.textContent = 'Showing ' + results.length + (results.length === 1 ? ' movie' : ' movies') + ' (out of ' + total + ').';
    } else {
      countEl.textContent = 'Showing all ' + results.length + (results.length === 1 ? ' movie.' : ' movies.');
    }
    emptyState.hidden = results.length > 0;
    grid.hidden = results.length === 0;
    if (heading && isFiltered) heading.textContent = 'Search results';
  }

  render(Movies.search(filters));
})();
