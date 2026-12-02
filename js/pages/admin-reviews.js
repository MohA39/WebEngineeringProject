/* Admin review queue: records from DB, action buttons only for Pending reviews. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;
  const list = qs('#admin-review-list');
  const message = qs('#page-message');
  const count = qs('#review-count');
  const pagination = qs('#review-pagination');
  const PAGE_SIZE = 5;
  if (Utils.getParam('notice') === 'rejected') Utils.showMessage(message, 'The review was rejected. The user can read the reason in My reviews.', 'success');

  function reviewCard(review) {
    const movie = DB.getById('movies', review.movieId);
    const user = DB.getById('users', review.userId);
    const movieName = movie ? movie.title : 'Deleted movie';
    const choice = h('button', { type: 'button', class: 'btn btn--small' }, 'Approve');
    const rejectToggle = h('button', { type: 'button', class: 'btn btn--small btn--reject' }, 'Reject');
    const reasonField = h('textarea', { id: 'reject-msg-' + review.id, rows: 3,
      maxlength: 300, placeholder: 'Reason for rejecting this review...', required: true });
    const rejectionForm = h('form', { class: 'rejection-inline', hidden: true },
      h('label', { for: reasonField.id }, 'Rejection message (required)'), reasonField,
      h('div', { class: 'review-actions' },
        h('button', { class: 'btn btn--small btn--reject', type: 'submit' }, 'Confirm rejection'),
        h('button', { class: 'btn btn--small btn--light', type: 'button', id: 'cancel-' + review.id }, 'Cancel')));
    const cancelButton = qs('#cancel-' + review.id, rejectionForm);
    cancelButton.addEventListener('click', () => { rejectionForm.hidden = true; reasonField.value = ''; });
    choice.addEventListener('click', () => {
      const result = Reviews.decide(review.id, 'Approved');
      Utils.showMessage(message, result.ok ? 'Review #' + review.id + ' approved.' : result.message, result.ok ? 'success' : 'error');
      render();
    });
    rejectToggle.addEventListener('click', () => {
      rejectionForm.hidden = !rejectionForm.hidden;
      if (!rejectionForm.hidden) reasonField.focus();
    });
    rejectionForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const result = Reviews.decide(review.id, 'Rejected', reasonField.value);
      if (!result.ok) { Utils.showMessage(message, result.message, 'error'); return; }
      Utils.showMessage(message, 'Review #' + review.id + ' rejected with a message.', 'success');
      render();
    });
    return h('article', { class: 'review-card' },
      h('div', { class: 'review-card__head' }, h('h2', null, movieName),
        h('span', { class: 'status status--' + review.status.toLowerCase() }, review.status)),
      h('p', { class: 'review-card__meta' }, 'Review #' + review.id + ' · by ' + (user ? user.username : 'Former user') +
        ' · Submitted ' + Utils.formatDate(review.reviewDate)),
      h('p', { class: 'review-card__meta' }, h('span', { class: 'stars' }, Utils.stars(review.rating)), ' ' + review.rating + ' / 5'),
      h('p', { class: 'review-card__text' }, review.comment),
      review.status === 'Rejected' ? h('div', { class: 'rejection-note' }, h('strong', null, 'Reason: '), review.rejectionMessage) : null,
      review.status === 'Pending' ? h('div', null,
        h('div', { class: 'review-actions' }, choice, rejectToggle,
          h('a', { class: 'btn btn--small btn--light', href: Utils.url('reviews/reject-review.html?id=' + review.id) }, 'Rejection page')),
        rejectionForm) : null
    );
  }
  function render() {
    clear(list);
    const reviews = Reviews.all().sort((a, b) =>
      Number(a.status !== 'Pending') - Number(b.status !== 'Pending') ||
      String(b.reviewDate).localeCompare(String(a.reviewDate)) || b.id - a.id);
    count.textContent = reviews.filter((r) => r.status === 'Pending').length + ' pending · ' + reviews.length + ' total reviews';
    const totalPages = Math.max(1, Math.ceil(reviews.length / PAGE_SIZE));
    const page = Utils.currentPage(totalPages);
    Utils.renderPager(pagination, page, totalPages);
    if (!reviews.length) list.appendChild(h('p', { class: 'empty-state' }, 'No reviews to manage yet.'));
    reviews.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).forEach((review) => list.appendChild(reviewCard(review)));
  }
  render();
})();