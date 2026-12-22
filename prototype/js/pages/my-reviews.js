/* My reviews - only the current user's records, with edit/resubmit and own-delete. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;
  const user = Auth.currentUser();
  const list = qs('#my-review-list');
  const empty = qs('#my-review-empty');
  const message = qs('#page-message');
  const dialog = qs('#review-delete-dialog');
  let deleteId = null;
  if (Utils.getParam('notice') === 'saved') Utils.showMessage(message, 'Your review was saved as Pending for admin approval.', 'success');

  function render() {
    clear(list);
    const rows = Reviews.mine(user.id);
    empty.hidden = rows.length !== 0;
    rows.forEach((review) => {
      const movie = DB.getById('movies', review.movieId);
      const title = movie ? movie.title : 'Deleted movie';
      const titleNode = movie
        ? h('a', { href: Utils.url('movies/movie-details.html?id=' + review.movieId) }, title)
        : title;
      const del = h('button', { type: 'button', class: 'btn btn--small btn--reject' }, 'Delete');
      del.addEventListener('click', () => {
        deleteId = review.id;
        qs('#delete-review-label').textContent = 'Delete your review of "' + title + '"? This cannot be undone.';
        dialog.showModal();
      });
      list.appendChild(h('article', { class: 'review-card' },
        h('div', { class: 'review-card__head' }, h('h2', null, titleNode),
          h('span', { class: 'status status--' + review.status.toLowerCase() }, review.status)),
        h('p', { class: 'review-card__meta' },
          h('span', { class: 'stars' }, Utils.stars(review.rating)), ' ', review.rating + ' / 5 · Submitted ' + Utils.formatDate(review.reviewDate)),
        h('p', { class: 'review-card__text' }, review.comment),
        review.status === 'Rejected'
          ? h('div', { class: 'rejection-note' }, h('strong', null, 'Rejection message from admin:'),
            h('p', null, review.rejectionMessage || 'No reason was provided.')) : null,
        h('div', { class: 'review-actions' },
          h('a', { class: 'btn btn--small btn--light', href: Utils.url('reviews/submit-review.html?reviewId=' + review.id) },
            review.status === 'Rejected' ? 'Edit and resubmit' : 'Edit review'), del)
      ));
    });
  }
  qs('#delete-review-cancel').addEventListener('click', () => dialog.close());
  qs('#delete-review-confirm').addEventListener('click', () => {
    const result = Reviews.removeOwn(deleteId); // Checks ownership again inside the service.
    dialog.close();
    Utils.showMessage(message, result.ok ? 'Your review was deleted.' : result.message, result.ok ? 'success' : 'error');
    render();
  });
  render();
})();
