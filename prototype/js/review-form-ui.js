/* Reusable form for the dedicated review page and the movie-details page.*/
const ReviewForm = (() => {
  'use strict';
  const { h, clear, qs } = Utils;

  function render(mount, options = {}) {
    if (!mount || !Auth.ready) return;
    const user = Auth.currentUser();
    if (!user || user.role !== 'user') return;
    clear(mount);

    const reviewId = options.reviewId;
    const editing = reviewId ? Reviews.byId(reviewId) : null;
    if (reviewId && (!editing || editing.userId !== user.id)) {
      mount.appendChild(h('p', { class: 'form-message form-message--error' }, 'Review not found or you do not own it.'));
      return;
    }
    const fixedId = Number(options.movieId || (editing && editing.movieId));
    const fixed = !!options.fixedMovie || !!editing;
    const initialMovie = fixedId ? DB.getById('movies', fixedId) : null;
    if (fixed && !initialMovie) {
      mount.appendChild(h('p', { class: 'form-message form-message--error' }, 'Movie not found.'));
      return;
    }

    const message = h('p', { class: 'form-message', hidden: true, id: 'review-form-message', role: 'status' });
    const movieSelect = h('select', { id: 'review-movie', name: 'movieId', required: true },
      h('option', { value: '' }, 'Choose a movie...'),
      DB.getAll('movies').map((movie) => h('option', { value: movie.id }, movie.title + ' (' + movie.releaseYear + ')')));
    movieSelect.value = initialMovie ? String(initialMovie.id) : '';
    const ratingSelect = h('select', { id: 'review-rating', name: 'rating', required: true },
      h('option', { value: '' }, 'Choose your rating...'),
      [1, 2, 3, 4, 5].map((n) => h('option', { value: n }, n + ' / 5')));
    const commentField = h('textarea', { id: 'review-comment', name: 'comment', required: true,
      minlength: 10, maxlength: 500, rows: 6, placeholder: 'What did you think of the story and characters?' });
    const submit = h('button', { type: 'submit', class: 'btn' }, 'Submit review');
    const form = h('form', { id: 'review-form' },
      fixed ? h('div', { class: 'form-row' }, h('strong', null, 'Movie: '), initialMovie.title)
        : h('div', { class: 'form-row' }, h('label', { for: 'review-movie' }, 'Movie'), movieSelect),
      h('div', { class: 'form-row' }, h('label', { for: 'review-rating' }, 'Your rating (1 = poor, 5 = excellent)'), ratingSelect),
      h('div', { class: 'form-row' }, h('label', { for: 'review-comment' }, 'Your review'), commentField,
        h('p', { class: 'hint' }, 'Required: 10 to 500 characters.')),
      message,
      h('div', { class: 'form-actions' }, submit,
        h('a', { class: 'btn btn--light', href: Utils.url('reviews/my-reviews.html') }, 'My reviews'))
    );
    mount.appendChild(form);
    Utils.enableInlineErrors(form);

    let currentEdit = editing;
    function updateForMovie() {
      if (!fixed) currentEdit = null;
      const id = fixed ? fixedId : Number(movieSelect.value);
      const stored = id ? Reviews.existing(user.id, id) : null;
      currentEdit = editing || stored;
      const duplicate = stored && !editing && stored.status !== 'Rejected';
      if (duplicate) {
        Utils.showMessage(message, 'You already have a ' + stored.status +
          ' review for this movie. Edit it from My reviews, or choose another movie.', 'error');
        submit.disabled = true;
      } else {
        Utils.hideMessage(message);
        submit.disabled = false;
      }
      if (currentEdit && (editing || currentEdit.status === 'Rejected')) {
        ratingSelect.value = String(currentEdit.rating);
        commentField.value = currentEdit.comment;
        submit.textContent = currentEdit.status === 'Rejected' ? 'Resubmit review' : 'Save changes';
      } else {
        ratingSelect.value = '';
        commentField.value = '';
        submit.textContent = 'Submit review';
      }
    }
    if (!fixed) movieSelect.addEventListener('change', updateForMovie);
    updateForMovie();

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const movieId = fixed ? fixedId : Number(movieSelect.value);
      if (!movieId) { Utils.showMessage(message, 'Please choose a movie.', 'error'); return; }
      const result = Reviews.save({ movieId, rating: ratingSelect.value,
        comment: commentField.value, reviewId: currentEdit ? currentEdit.id : null });
      if (!result.ok) { Utils.showMessage(message, result.message, 'error'); return; }
      window.location.href = Utils.url('reviews/my-reviews.html?notice=saved');
    });
  }
  return { render };
})();