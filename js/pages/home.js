/*home page categories and featured movies are generated from DB records. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;
  const visitor = Auth.currentUser();
  const categories = qs('#genre-tiles');
  const featured = qs('#featured-movies');
  const desc = {
    'Comedy': 'Feel-good laughs and memorable characters.',
    'Drama': 'Stories that stay with you long after the credits.',
    'Romance': 'Love stories, rom-coms and unexpected connections.',
    'Family': 'Comfort films to enjoy together.',
    'Thriller': 'Twists, mysteries, and edge-of-your-seat moments.',
    'Documentary': 'Real stories and unforgettable discoveries.',
    'Science Fiction': 'Other worlds, inventive ideas and new possibilities.'
  };

  const accessUrl = (movieId) => Utils.url(visitor
    ? 'movies/movie-details.html?id=' + movieId : 'auth/login.html');
  clear(categories);
  Movies.GENRES.forEach((genre) => {
    const count = Movies.search({ genre }).length;
    categories.appendChild(h('a', { class: 'type', href: Utils.url('movies/movies.html?genre=' + encodeURIComponent(genre)) },
      h('span', { class: Movies.tagClass(genre) }, genre),
      h('p', null, desc[genre] || 'Explore this genre.'),
      h('small', null, count + (count === 1 ? ' film' : ' films'))));
  });

  const items = DB.getAll('movies').sort((a, b) =>
    Number(!!b.poster) - Number(!!a.poster) ||
    (Movies.averageRating(b.id).average || 0) - (Movies.averageRating(a.id).average || 0))
    .slice(0, 3);
  clear(featured);
  items.forEach((movie) => {
    featured.appendChild(h('article', { class: 'card' },
      h('a', { class: 'card__poster', href: accessUrl(movie.id) }, Movies.posterElement(movie)),
      h('div', { class: 'card__body' }, h('h3', null, movie.title),
        h('p', { class: 'card__meta' }, movie.releaseYear + ' · ' + movie.genre + ' · ' + movie.director),
        h('p', null, h('span', { class: 'rating' }, Movies.ratingText(movie.id))),
        h('a', { href: accessUrl(movie.id) }, visitor ? 'Read reviews' : 'Log in to read reviews'))));
  });
  if (!items.length) featured.appendChild(h('p', { class: 'empty-state' }, 'No movies have been added yet.'));

  const browse = qs('#home-browse');
  const heroJoin = qs('#home-join');
  const cta = qs('#home-cta');
  if (visitor && Auth.hasRole(visitor, 'admin')) {
    browse.href = Auth.homeUrlFor(visitor.role);
    browse.textContent = 'Manage movies';
    heroJoin.href = Auth.homeUrlFor(visitor.role);
    heroJoin.textContent = visitor.role === 'superAdmin' ? 'Manage users' : 'Review queue';
    cta.href = Auth.homeUrlFor(visitor.role);
    cta.textContent = 'Go to admin dashboard';
  } else if (visitor) {
    browse.href = Utils.url('movies/movies.html');
    heroJoin.href = Utils.url('reviews/submit-review.html');
    heroJoin.textContent = 'Write a review';
    cta.href = Utils.url('reviews/submit-review.html');
    cta.textContent = 'Write a review';
  } else {
    browse.href = Utils.url('auth/login.html');
    browse.textContent = 'Log in to browse';
    heroJoin.href = Utils.url('auth/signup.html');
    cta.href = Utils.url('auth/signup.html');
  }
})();
