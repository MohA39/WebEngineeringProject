/* Reuse the same review form directly below the movie's Approved reviews. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const mount = Utils.qs('#review-form-mount');
  if (mount) {
    mount.appendChild(Utils.h('h3', null, 'Your review'));
    const box = Utils.h('div', { class: 'form-panel' });
    mount.appendChild(box);
    ReviewForm.render(box, { movieId: mount.dataset.movieId, fixedMovie: true });
  }
})();
