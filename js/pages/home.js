/*
 * Home page. Everything here comes from storage: genre tiles, featured films, and the
 * buttons / dashboard that match the visitor's role (guest, user, admin, super admin).
 */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;
  const visitor = Auth.currentUser();
  const isAdmin = Auth.hasRole(visitor, 'admin');
  const isSuper = !!visitor && visitor.role === 'superAdmin';

  const categories = qs('#genre-tiles');
  const featured = qs('#featured-movies');
  const browse = qs('#home-browse');
  const heroJoin = qs('#home-join');
  const seeAll = qs('#home-see-all');
  const ctaSection = qs('#home-cta-section');
  const dashboard = qs('#admin-dashboard');

  const desc = {
    'Comedy': 'Live, laugh, haha..',
    'Drama': 'Get ready for lots of crying',
    'Romance': 'Lighthearted and fun',
    'Family': 'Comfort films to enjoy together.',
    'Thriller': 'Twists, mysteries, and edge-of-your-seat moments.',
    'Documentary': 'Rules broken, hearts cracked open.',
    'Science Fiction': 'The unexpected, odd and many more'
  };

  // ---- genre tiles: each one opens the movie list already filtered ----
  clear(categories);
  Movies.GENRES.forEach((genre) => {
    const count = Movies.search({ genre }).length;
    const href = Utils.url('movies/movies.html?genre=' + encodeURIComponent(genre));
    categories.appendChild(h('a', { class: 'type', href: visitor ? href : Utils.url('auth/login.html') },
      h('span', { class: Movies.tagClass(genre) }, genre),
      h('p', null, desc[genre] || 'Explore this genre.'),
      h('small', null, count + (count === 1 ? ' film' : ' films'))));
  });

  // ---- featured films: three movies, best average rating first ----
  const detailsUrl = (movie) => Utils.url(visitor ? 'movies/movie-details.html?id=' + movie.id : 'auth/login.html');
  const items = DB.getAll('movies')
    .sort((a, b) => (Movies.averageRating(b.id).average || 0) - (Movies.averageRating(a.id).average || 0) || a.id - b.id)
    .slice(0, 3);
  clear(featured);
  items.forEach((movie) => {
    featured.appendChild(h('article', { class: 'card' },
      h('a', { class: 'card__poster', href: detailsUrl(movie) }, Movies.posterElement(movie)),
      h('div', { class: 'card__body' },
        h('h3', null, movie.title),
        h('p', { class: 'card__meta' }, movie.releaseYear + ' \u00B7 ' + movie.genre + ' \u00B7 ' + movie.director),
        h('p', null, h('span', { class: 'rating' }, Movies.ratingText(movie.id))),
        h('a', { href: detailsUrl(movie) }, visitor ? 'Read reviews' : 'Log in to read reviews'))));
  });
  if (!items.length) featured.appendChild(h('p', { class: 'empty-state' }, 'No movies have been added yet.'));

  // ---- buttons by role ----
  if (visitor && isAdmin) {
    browse.href = Utils.url('movies/manage-movies.html');
    browse.textContent = 'Manage movies';
    heroJoin.href = Utils.url(isSuper ? 'admin/manage-users.html' : 'reviews/admin-reviews.html');
    heroJoin.textContent = isSuper ? 'Manage users' : 'Review queue';
    seeAll.href = Utils.url('movies/manage-movies.html');
    seeAll.textContent = 'Manage movies';
    qs('#home-genres').hidden = true;   // the movie list is for members; admins use Manage movies
    qs('.hero').hidden = true;          // admins land on their dashboard, not the visitor banner
    qs('.swatches').hidden = true;
  } else if (visitor) {
    heroJoin.href = Utils.url('reviews/submit-review.html');
    heroJoin.textContent = 'Write a review';
  } else {
    browse.href = Utils.url('auth/login.html');
    browse.textContent = 'Log in to browse';
    seeAll.href = Utils.url('auth/login.html');
  }
  if (visitor) ctaSection.hidden = true;   // "join us" is only for visitors

  // ---- admin dashboard: counts read from storage every time ----
  if (visitor && isAdmin) {
    const reviews = DB.getAll('reviews');
    const countOf = (status) => reviews.filter((r) => r.status === status).length;
    const pending = countOf('Pending');
    const stats = [
      ['Movies', DB.getAll('movies').length],
      ['Pending reviews', pending],
      ['Approved reviews', countOf('Approved')],
      ['Rejected reviews', countOf('Rejected')]
    ];
    const pendingAdmins = DB.find('users', (u) => u.status === 'Pending').length;
    if (isSuper) {
      stats.push(['Members', DB.find('users', (u) => u.role !== 'superAdmin').length]);
      stats.push(['Pending admin requests', pendingAdmins]);
    }

    qs('#dashboard-title').textContent = (isSuper ? 'Super admin' : 'Admin') + ' dashboard \u2014 welcome, ' + visitor.username;
    stats.forEach(([label, value]) => {
      qs('#dashboard-stats').appendChild(h('div', { class: 'stat' }, h('strong', null, value), h('span', null, label)));
    });
    const links = [
      ['Review queue' + (pending ? ' (' + pending + ')' : ''), 'reviews/admin-reviews.html', pending ? 'btn' : 'btn btn--light'],
      ['Manage movies', 'movies/manage-movies.html', 'btn btn--light'],
      ['Add a movie', 'movies/add-movie.html', 'btn btn--light']
    ];
    if (isSuper) links.push(['Manage users' + (pendingAdmins ? ' (' + pendingAdmins + ' to approve)' : ''),
      'admin/manage-users.html' + (pendingAdmins ? '?status=Pending' : ''), pendingAdmins ? 'btn' : 'btn btn--light']);
    links.forEach(([label, path, cls]) => qs('#dashboard-links').appendChild(h('a', { class: cls, href: Utils.url(path) }, label)));
    dashboard.hidden = false;
  }
})();
