/*
 * navbar.js - the one navigation bar every page loads.
 * It fills <header class="navbar" id="site-navbar"></header> from the session role:
 * guests see Home / Log in / Sign up, each role sees only its own links, its username and Log out.
 * To add links for a role, edit LINKS below.
 */
(() => {
  'use strict';
  const { h } = Utils;
  const header = document.getElementById('site-navbar');
  if (!header) return;

  // [label, path from the site root, optional button class]
  const LINKS = {
    guest: [
      ['Home', 'index.html'],
      ['Log in', 'auth/login.html'],
      ['Sign up', 'auth/signup.html', 'btn btn--small']
    ],
    user: [
      ['Home', 'index.html'],
      ['Movies', 'movies/movies.html'],
      ['Write a review', 'reviews/submit-review.html'],
      ['My reviews', 'reviews/my-reviews.html']
    ],
    superAdmin: [
      ['Home', 'index.html'],
      ['Manage users', 'admin/manage-users.html'],
      ['Manage movies', 'movies/manage-movies.html'],
      ['Add movie', 'movies/add-movie.html'],
      ['Review queue', 'reviews/admin-reviews.html']
    ],
    admin: [
      ['Home', 'index.html'],
      ['Manage movies', 'movies/manage-movies.html'],
      ['Add movie', 'movies/add-movie.html'],
      ['Review queue', 'reviews/admin-reviews.html']
    ]
  };

  const user = Auth.currentUser();
  let key = 'guest';
  if (user) key = LINKS[user.role] ? user.role : (['admin', 'user'].find((r) => Auth.hasRole(user, r)) || 'user');

  const here = window.location.pathname;
  const items = LINKS[key].map(([label, path, cls]) => {
    const href = Utils.url(path);
    const current = new URL(href).pathname === here;
    return h('li', null, h('a', { href, class: cls || false, 'aria-current': current ? 'page' : false }, label));
  });

  if (user) {
    items.push(h('li', null, h('span', { class: 'navbar__user' }, user.username)));
    const logout = h('a', { class: 'btn btn--small btn--light', href: Utils.url('auth/login.html'), id: 'logout-link' }, 'Log out');
    logout.addEventListener('click', (event) => {
      event.preventDefault();
      Auth.logout();
    });
    items.push(h('li', null, logout));
  }

  const brand = h('a', { class: 'navbar__brand', href: Utils.url('index.html') },
    'Review ', h('span', null, 'Book'),
    key === 'user' || key === 'guest' ? null : h('small', { class: 'navbar__badge' }, key === 'superAdmin' ? 'Super Admin' : 'Admin'));

  header.appendChild(h('nav', { class: 'navbar__inner', 'aria-label': 'Main' },
    brand,
    h('input', { type: 'checkbox', id: 'nav-toggle', class: 'navbar__toggle' }),
    h('label', { for: 'nav-toggle', class: 'navbar__burger', 'aria-label': 'Toggle menu' }, '\u2630'),
    h('ul', { class: 'navbar__links' }, items)
  ));
})();
