/* delete-movie.js - confirmation page for deleting one movie (?id=). The list page also has a dialog. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs } = Utils;

  const box = qs('#confirm-box');
  const message = qs('#form-message');
  const idParam = Utils.getParam('id');
  const movie = /^\d+$/.test(idParam || '') ? DB.getById('movies', idParam) : null;

  if (!movie) {
    box.hidden = true;
    Utils.showMessage(message, 'This movie could not be found. It may already have been deleted.', 'error');
    return;
  }
  if (!Movies.canManage(movie)) {
    box.hidden = true;
    Utils.showMessage(message, 'You can delete only the movies you added. This one belongs to ' +
      Movies.creatorName(movie) + '.', 'error');
    return;
  }

  const reviews = Movies.reviewCount(movie.id);
  qs('#confirm-title').textContent = 'Delete \u201C' + movie.title + '\u201D?';
  qs('#confirm-text').textContent = 'This permanently removes the movie and also deletes all its reviews (' + reviews +
    (reviews === 1 ? ' review' : ' reviews') + '). It cannot be undone. Make sure this is the right film before you continue.';
  const facts = qs('#confirm-facts');
  [['Movie ID', movie.id], ['Title', movie.title], ['Genre', movie.genre],
   ['Release year', movie.releaseYear], ['Director', movie.director]].forEach(([label, value]) => {
    facts.appendChild(h('p', null, h('strong', null, label + ': '), value));
  });

  qs('#confirm-delete').addEventListener('click', () => {
    if (Movies.deleteWithReviews(movie.id) === -1) {
      Utils.showMessage(message, 'This movie could not be deleted.', 'error');
      return;
    }
    window.location.href = Utils.url('movies/manage-movies.html?notice=deleted');
  });
})();