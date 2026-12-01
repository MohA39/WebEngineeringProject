/* using a real review ID from ?id=. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs } = Utils;
  const id = Utils.getParam('id');
  const review = /^\d+$/.test(id || '') ? Reviews.byId(id) : null;
  const summary = qs('#reject-summary');
  const form = qs('#reject-form');
  const message = qs('#page-message');
  if (!review || review.status !== 'Pending') {
    summary.hidden = true;
    form.hidden = true;
    Utils.showMessage(message, 'This review does not exist or is no longer Pending.', 'error');
    return;
  }
  const movie = DB.getById('movies', review.movieId);
  const user = DB.getById('users', review.userId);
  summary.appendChild(h('div', { class: 'review-card__head' },
    h('h2', null, movie ? movie.title : 'Deleted movie'),
    h('span', { class: 'status status--pending' }, 'Pending')));
  summary.appendChild(h('p', { class: 'review-card__meta' },
    'Review #' + review.id + ' · by ' + (user ? user.username : 'Former member') + ' · ' + Utils.formatDate(review.reviewDate)));
  summary.appendChild(h('p', { class: 'review-card__meta' }, Utils.stars(review.rating) + ' · ' + review.rating + ' / 5'));
  summary.appendChild(h('p', { class: 'review-card__text' }, review.comment));
  Utils.enableInlineErrors(form);
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const result = Reviews.decide(review.id, 'Rejected', qs('#rejection-message').value);
    if (!result.ok) { Utils.showMessage(message, result.message, 'error'); return; }
    window.location.href = Utils.url('reviews/admin-reviews.html?notice=rejected');
  });
})();