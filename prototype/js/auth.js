/*
 * auth.js - accounts, login session and page guards.
 *
 * Roles stored with the user: 'user' | 'admin'.
 * A role can also count as another one (ALSO_COUNTS_AS) so a new role can reuse existing
 * pages without editing every guard.
 *
 * Page guard: put data-guard on <html>:
 *   data-guard="user"          logged-in users only
 *   data-guard="admin"         admins only
 *   data-guard="user,admin"    either role
 *   data-guard="guest"         visitors only (login / sign-up): a logged-in user is sent home
 * The page body stays hidden (see style.css) until the guard passes.
 * Page scripts start with:  if (!Auth.ready) return;
 */
const Auth = (() => {
  'use strict';

  const HOME_BY_ROLE = { user: 'movies/movies.html', admin: 'movies/manage-movies.html', superAdmin: 'admin/manage-users.html' };
  const ALSO_COUNTS_AS = { superAdmin: ['admin'] };
  const LOGIN_PAGE = 'auth/login.html';
  const DENIED_PAGE = 'admin/access-denied.html';
  const ROLES = ['user', 'admin'];

  const USERNAME_PATTERN = /^[A-Za-z0-9_]{3,20}$/;
  const PASSWORD_PATTERN = /^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9]).{8,}$/;
  const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  let ready = false;

  const lower = (text) => String(text === null || text === undefined ? '' : text).trim().toLowerCase();
  const withoutPassword = (user) => {
    const copy = Object.assign({}, user);
    delete copy.password;
    return copy;
  };

  /** The logged-in user (without the password), or null. A deleted account counts as logged out. */
  function currentUser() {
    const session = DB.getSession();
    if (!session) return null;
    const user = DB.getById('users', session.userId);
    if (!user) {
      DB.clearSession();
      return null;
    }
    if (user.status !== 'Active') {   // deactivated while logged in -> logged out
      DB.clearSession();
      return null;
    }
    return withoutPassword(user);
  }

  /** True if the user has this role, directly or through ALSO_COUNTS_AS. */
  function hasRole(user, role) {
    if (!user) return false;
    return user.role === role || (ALSO_COUNTS_AS[user.role] || []).indexOf(role) !== -1;
  }

  /** Path (relative to the site root) of the main page for a role. */
  function homePathFor(role) {
    if (HOME_BY_ROLE[role]) return HOME_BY_ROLE[role];
    const inherited = (ALSO_COUNTS_AS[role] || []).find((r) => HOME_BY_ROLE[r]);
    return inherited ? HOME_BY_ROLE[inherited] : 'index.html';
  }
  const homeUrlFor = (role) => Utils.url(homePathFor(role));

  function isUsernameTaken(username, exceptId) {
    const wanted = lower(username);
    return DB.find('users', (u) => lower(u.username) === wanted && u.id !== exceptId).length > 0;
  }
  function isEmailTaken(email, exceptId) {
    const wanted = lower(email);
    return DB.find('users', (u) => lower(u.email) === wanted && u.id !== exceptId).length > 0;
  }

  /**
   * Validates again (never trust only the form) and saves the new user.
   * Returns { ok: true, user } or { ok: false, errors: { field: message } }.
   */
  function register(data) {
    const errors = {};
    const username = String(data.username || '').trim();
    const email = String(data.email || '').trim();
    const password = String(data.password || '');

    if (!USERNAME_PATTERN.test(username)) errors.username = 'Use 3-20 letters, digits or underscores.';
    else if (isUsernameTaken(username)) errors.username = 'That username is already taken.';
    if (!EMAIL_PATTERN.test(email)) errors.email = 'Enter a valid email address.';
    else if (isEmailTaken(email)) errors.email = 'That email is already registered.';
    if (!PASSWORD_PATTERN.test(password)) errors.password = 'At least 8 characters with an uppercase letter, a lowercase letter and a digit.';
    if (password !== data.confirm) errors.confirm = 'Passwords do not match.';
    if (ROLES.indexOf(data.role) === -1) errors.role = 'Choose a role.';

    if (Object.keys(errors).length > 0) return { ok: false, errors };
    // Admin accounts need Super Admin approval, unless the Super Admin is the one creating them.
    const actor = currentUser();
    const bySuperAdmin = !!actor && actor.role === 'superAdmin';
    const status = data.role === 'admin' && !bySuperAdmin ? 'Pending' : 'Active';
    const user = DB.insert('users', { username, email, password, role: data.role, status });
    if (!user) return { ok: false, errors: { form: 'Could not save your account. Browser storage may be full or blocked.' } };
    return { ok: true, user: withoutPassword(user) };
  }

  /** One generic message for any failure, so it never reveals which field was wrong. */
  function login(username, password) {
    const wanted = lower(username);
    const user = DB.find('users', (u) => lower(u.username) === wanted)[0];
    if (!user || user.password !== password) return { ok: false, message: 'Invalid username or password' };
    if (user.status === 'Pending')
      return { ok: false, message: 'Your admin account is waiting for Super Admin approval.' };
    if (user.status === 'Deactivated')
      return { ok: false, message: 'This account has been deactivated. Contact the Super Admin.' };
    DB.setSession({ userId: user.id });
    return { ok: true, user: withoutPassword(user) };
  }

  function logout() {
    DB.clearSession();
    window.location.replace(Utils.url(LOGIN_PAGE));
  }

  function runPageGuard() {
    const root = document.documentElement;
    const rule = root.getAttribute('data-guard');
    if (!rule) {
      ready = true;
      return;
    }
    const user = currentUser();

    if (rule === 'guest') {
      if (user) {
        window.location.replace(homeUrlFor(user.role));
        return;
      }
    } else {
      const allowed = rule.split(',').map((r) => r.trim()).filter(Boolean);
      if (!user) {
        window.location.replace(Utils.url(LOGIN_PAGE));
        return;
      }
      if (!allowed.some((role) => hasRole(user, role))) {
        window.location.replace(Utils.url(DENIED_PAGE));
        return;
      }
    }
    ready = true;
    root.classList.add('guard-ok');
  }

  runPageGuard();

  return {
    get ready() { return ready; },
    currentUser, hasRole, homePathFor, homeUrlFor,
    isUsernameTaken, isEmailTaken, register, login, logout
  };
})();
