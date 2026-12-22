/* access-denied.js - offer the right way out: log in for visitors, the home page for members. */
(() => {
  'use strict';
  const user = Auth.currentUser();
  const login = Utils.qs('#denied-login');
  const home = Utils.qs('#denied-home');
  if (!user || !login) return;
  login.href = Auth.homeUrlFor(user.role);
  login.textContent = 'Go to my page';
  if (home) home.hidden = false;
})();
