/* manage-movies.js - admin movie list: View, Edit, Delete (with a confirmation dialog), Add. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;

  const tbody = qs('#movies-tbody');
  const pageMessage = qs('#page-message');
  const dialog = qs('#delete-dialog');
  const dialogTitle = qs('#delete-dialog-title');
  const dialogText = qs('#delete-dialog-text');
  const pagination = qs('#movie-pagination');
  const PAGE_SIZE = 6;
  let pendingId = null;

  const NOTICES = { added: 'Movie added.', updated: 'Movie updated.', deleted: 'Movie deleted.' };
  const notice = NOTICES[Utils.getParam('notice')];
  if (notice) Utils.showMessage(pageMessage, notice, 'success');

  function row(movie) {
    // Edit / Delete only for the movie's creator or the Super Admin; everyone else can still view it.
    const mine = Movies.canManage(movie);
    let deleteButton = null;
    if (mine) {
      deleteButton = h('button', { type: 'button', class: 'btn btn--small btn--danger' }, 'Delete');
      deleteButton.addEventListener('click', () => openDialog(movie));
    }
    return h('tr', null,
      h('td', null, movie.id),
      h('td', null, movie.title),
      h('td', null, movie.genre),
      h('td', null, movie.releaseYear),
      h('td', null, movie.director),
      h('td', null, Movies.creatorName(movie)),
      h('td', null, h('div', { class: 'table-actions' },
        h('a', { class: 'btn btn--small btn--light', href: Utils.url('movies/movie-details.html?id=' + movie.id) }, 'View'),
        mine ? h('a', { class: 'btn btn--small btn--light', href: Utils.url('movies/edit-movie.html?id=' + movie.id) }, 'Edit') : null,
        deleteButton,
        mine ? null : h('span', { class: 'hint' }, 'View only')))
    );
  }

  function render() {
    clear(tbody);
    const movies = DB.getAll('movies');
    const totalPages = Math.max(1, Math.ceil(movies.length / PAGE_SIZE));
    const page = Utils.currentPage(totalPages);
    Utils.renderPager(pagination, page, totalPages);
    if (movies.length === 0) {
      tbody.appendChild(h('tr', null, h('td', { colspan: 7 }, 'There are no movies yet. Use \u201CAdd a new movie\u201D to create one.')));
      return;
    }
    movies.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).forEach((movie) => tbody.appendChild(row(movie)));
  }

  function openDialog(movie) {
    pendingId = movie.id;
    const reviews = Movies.reviewCount(movie.id);
    dialogTitle.textContent = 'Delete \u201C' + movie.title + '\u201D?';
    dialogText.textContent = 'This permanently removes the movie and also deletes all its reviews (' + reviews +
      (reviews === 1 ? ' review' : ' reviews') + '). This cannot be undone.';
    dialog.showModal();
  }

  qs('#delete-cancel').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  qs('#delete-confirm').addEventListener('click', () => {
    const movie = DB.getById('movies', pendingId);
    const removedReviews = Movies.deleteWithReviews(pendingId);
    dialog.close();
    render();
    if (removedReviews === -1 || !movie) {
      Utils.showMessage(pageMessage, 'That movie no longer exists, or you are not allowed to delete it.', 'error');
    } else {
      Utils.showMessage(pageMessage, '\u201C' + movie.title + '\u201D was deleted together with ' + removedReviews +
        (removedReviews === 1 ? ' review.' : ' reviews.'), 'success');
    }
    pendingId = null;
  });

  render();
})();
