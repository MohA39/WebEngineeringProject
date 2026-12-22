/*
 * footer.js - the shared footer, filled from the session role.
 * Fills <footer class="footer" id="site-footer"></footer>.
 */
(() => {
  'use strict';
  const { h } = Utils;
  const footer = document.getElementById('site-footer');
  if (!footer) return;

  const user = Auth.currentUser();
  const link = (label, path) => h('li', null, h('a', { href: Utils.url(path) }, label));
  const column = (title, links) => h('div', null, h('h3', null, title), h('ul', null, links));

  const columns = [];
  if (!user) {
    columns.push(column('Explore', [link('Home', 'index.html')]));
    columns.push(column('Account', [link('Log in', 'auth/login.html'), link('Sign up', 'auth/signup.html')]));
  } else if (Auth.hasRole(user, 'admin')) {
    columns.push(column('Explore', [link('Home', 'index.html')]));
    columns.push(column('Admin', [
      link('Manage movies', 'movies/manage-movies.html'),
      link('Add movie', 'movies/add-movie.html'),
      link('Review queue', 'reviews/admin-reviews.html'),
      ...(user.role === 'superAdmin' ? [link('Manage users', 'admin/manage-users.html')] : [])
    ]));
  } else {
    columns.push(column('Explore', [
      link('Home', 'index.html'),
      link('All movies', 'movies/movies.html'),
      link('Search', 'movies/search-results.html')
    ]));
    columns.push(column('Account', [
      link('Write a review', 'reviews/submit-review.html'),
      link('My reviews', 'reviews/my-reviews.html')
    ]));
  }

  footer.appendChild(h('div', { class: 'container' },
    h('div', { class: 'footer__grid' },
      h('div', null,
        h('p', { class: 'footer__brand' }, 'review book'),
        h('p', null, 'Review book! a website made for film reviewing, written by the people who watched them on repeat.')),
      columns),
    h('p', { class: 'footer__bottom' },
      '\u00A9 2026 review book \u2014 a student group project. Film titles belong to their respective owners. >_<')
  ));
})();
