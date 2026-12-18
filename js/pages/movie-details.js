/*
 * movie-details.js - one movie, read from ?id=. Shows every field, the average rating and the
 * Approved reviews. Users also get an empty #review-form-mount where the review form goes;
 * admins can view the page but get no review form.
 */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs } = Utils;

  const root = qs('#movie-detail');
  const missing = qs('#movie-missing');
  const user = Auth.currentUser();
  const isAdmin = Auth.hasRole(user, 'admin');

  const backPath = isAdmin ? 'movies/manage-movies.html' : 'movies/movies.html';
  const crumb = qs('#back-crumb');
  crumb.href = Utils.url(backPath);
  crumb.textContent = isAdmin ? 'Manage movies' : 'Movies';

  const idParam = Utils.getParam('id');
  const movie = /^\d+$/.test(idParam || '') ? DB.getById('movies', idParam) : null;
  if (!movie) {
    missing.hidden = false;
    qs('#missing-back').href = Utils.url(backPath);
    return;
  }
  document.title = movie.title + ' - Review Book';

  const fact = (label, value) => h('p', null, h('strong', null, label + ': '), value);

  function reviewBlock(review) {
    const author = DB.getById('users', review.userId);
    return h('div', { class: 'movie-review' },
      h('span', { class: 'stars' }, Utils.stars(review.rating)),
      ' ',
      h('span', { class: 'rating' }, review.rating + ' / 5'),
      h('blockquote', null, '\u201C' + review.comment + '\u201D'),
      h('p', { class: 'reviewer' }, '\u2014 ' + (author ? author.username : 'Former member') + ' \u00B7 ' + Utils.formatDate(review.reviewDate))
    );
  }

  const reviews = Movies.approvedReviews(movie.id);
  const reviewSection = h('div', { class: 'movie-reviews', id: 'approved-reviews' },
    h('h3', null, 'Reviews'),
    reviews.length ? reviews.map(reviewBlock) : h('p', null, 'No approved reviews yet.')
  );

  const actions = h('div', { class: 'movie-actions' },
    h('a', { class: 'btn btn--light', href: Utils.url(backPath) }, isAdmin ? 'Back to manage movies' : 'Back to all movies'),
    Movies.canManage(movie, user) ? h('a', { class: 'btn', href: Utils.url('movies/edit-movie.html?id=' + movie.id) }, 'Edit this movie') : null
  );

  root.appendChild(h('div', { class: 'movie-detail__poster' }, Movies.posterElement(movie)));
  root.appendChild(h('div', { class: 'movie-detail__content' },
    h('div', null,
      h('span', { class: Movies.tagClass(movie.genre) }, movie.genre),
      h('h2', null, movie.title)),
    h('div', { class: 'movie-facts' },
      fact('Movie ID', movie.id),
      fact('Genre', movie.genre),
      fact('Release year', movie.releaseYear),
      fact('Director', movie.director),
      fact('Average rating', Movies.ratingText(movie.id)),
      isAdmin ? fact('Created by', Movies.creatorName(movie)) : null),
    h('div', { class: 'movie-summary' },
      h('h3', null, 'What\u2019s the story?'),
      h('p', null, movie.description)),
    reviewSection,
    isAdmin ? null : h('div', { id: 'review-form-mount', class: 'review-form-mount', 'data-movie-id': movie.id }),
    actions
  ));
  root.hidden = false;
})();
