/*
 * Super Admin: manage every account.
 *  - Pending admin requests: Approve or Reject (reject deletes the request).
 *  - Active accounts: change role (Save only when it changed), Deactivate, Delete.
 *  - Deactivated accounts: Reactivate or Delete.
 *  - Add an admin account (active straight away).
 * When an admin is demoted or deleted, their movies are handed over to the Super Admin so no
 * movie is left without an owner. Every action re-checks the rules, not only the hidden buttons.
 * Filters (?q, ?role, ?status) and ?page= are read from the URL like the other admin lists.
 */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear, normalize } = Utils;

  const tbody = qs('#users-tbody');
  const message = qs('#page-message');
  const dialog = qs('#delete-user-dialog');
  const pagination = qs('#user-pagination');
  const PAGE_SIZE = 6;
  const ROLE_LABEL = { user: 'User', admin: 'Administrator', superAdmin: 'Super Admin' };
  const STATUSES = ['Pending', 'Active', 'Deactivated'];
  // Which status changes are allowed from each status.
  const NEXT_STATUS = { Pending: ['Active'], Active: ['Deactivated'], Deactivated: ['Active'] };
  let pendingDelete = null;

  const ok = (text) => ({ ok: true, message: text });
  const fail = (text) => ({ ok: false, message: text });
  const plural = (n, word) => n + ' ' + word + (n === 1 ? '' : 's');

  // ---------- filters from the URL ----------
  const filters = {
    q: (Utils.getParam('q') || '').trim(),
    role: ROLE_LABEL[Utils.getParam('role')] ? Utils.getParam('role') : '',
    status: STATUSES.indexOf(Utils.getParam('status')) !== -1 ? Utils.getParam('status') : ''
  };
  qs('#filter-q').value = filters.q;
  qs('#filter-role').value = filters.role;
  qs('#filter-status').value = filters.status;

  // ---------- rules ----------

  /** The account the Super Admin may act on, or null (never yourself, never another Super Admin). */
  function target(id) {
    const actor = Auth.currentUser();
    const account = DB.getById('users', id);
    return actor && actor.role === 'superAdmin' && account && account.id !== actor.id && account.role !== 'superAdmin'
      ? account : null;
  }
  const reviewsOf = (id) => DB.find('reviews', (r) => r.userId === Number(id));
  const moviesOf = (id) => DB.find('movies', (m) => m.createdBy === Number(id));

  /** Gives every movie of `fromId` to the logged-in Super Admin. Returns how many moved. */
  function handOverMovies(fromId) {
    const to = Auth.currentUser().id;
    const movies = moviesOf(fromId);
    movies.forEach((m) => DB.update('movies', m.id, { createdBy: to }));
    return movies.length;
  }
  const handOverText = (n) => (n ? ' ' + plural(n, 'movie') + ' handed over to you.' : '');

  function changeRole(id, role) {
    const account = target(id);
    if (!account || (role !== 'user' && role !== 'admin')) return fail('Role change not permitted.');
    if (account.status !== 'Active') return fail('Only active accounts can change role.');
    if (account.role === role) return fail(account.username + ' is already ' + ROLE_LABEL[role] + '.');
    const moved = account.role === 'admin' ? handOverMovies(account.id) : 0;
    if (!DB.update('users', account.id, { role })) return fail('Could not update the account.');
    return ok(account.username + ' is now ' + ROLE_LABEL[role] + '.' + handOverText(moved));
  }

  function setStatus(id, status) {
    const account = target(id);
    if (!account || (NEXT_STATUS[account.status] || []).indexOf(status) === -1) return fail('Status change not permitted.');
    if (!DB.update('users', account.id, { status })) return fail('Could not update the account.');
    if (account.status === 'Pending') return ok(account.username + '’s admin request was approved. They can log in now.');
    return ok(account.username + (status === 'Active' ? ' was reactivated.' : ' was deactivated and can no longer log in.'));
  }

  function deleteAccount(id) {
    const account = target(id);
    if (!account) return fail('Account deletion not permitted.');
    const wasRequest = account.status === 'Pending';
    const moved = handOverMovies(account.id);
    const removed = DB.removeWhere('reviews', (r) => r.userId === account.id);
    if (!DB.remove('users', account.id)) return fail('Could not delete the account.');
    if (wasRequest) return ok(account.username + '’s admin request was rejected and removed.');
    return ok('Deleted ' + account.username + ' and ' + plural(removed, 'review') + '.' + handOverText(moved));
  }

  // ---------- table ----------

  function matches(account) {
    if (filters.role && account.role !== filters.role) return false;
    if (filters.status && account.status !== filters.status) return false;
    if (filters.q) {
      const q = normalize(filters.q);
      if (normalize(account.username).indexOf(q) === -1 && normalize(account.email).indexOf(q) === -1) return false;
    }
    return true;
  }

  function button(label, cls, onClick) {
    const b = h('button', { type: 'button', class: 'btn btn--small ' + (cls || '') }, label);
    b.addEventListener('click', onClick);
    return b;
  }
  function report(result) {
    Utils.showMessage(message, result.message, result.ok ? 'success' : 'error');
    render();
  }

  function openDelete(account) {
    pendingDelete = account.id;
    const nReviews = reviewsOf(account.id).length;
    const nMovies = moviesOf(account.id).length;
    if (account.status === 'Pending') {
      qs('#delete-user-title').textContent = 'Reject ' + account.username + '’s admin request?';
      qs('#delete-user-warning').textContent = 'The request and the account are removed. They can sign up again later.';
      qs('#confirm-user-delete').textContent = 'Reject request';
    } else {
      qs('#delete-user-title').textContent = 'Delete ' + account.username + '?';
      qs('#delete-user-warning').textContent = 'This deletes the account and ' + plural(nReviews, 'review') +
        ' written by them.' + (nMovies ? ' Their ' + plural(nMovies, 'movie') + ' will be handed over to you.' : '') +
        ' This cannot be undone.';
      qs('#confirm-user-delete').textContent = 'Delete account';
    }
    dialog.showModal();
  }

  function actionsFor(account, roleSelect) {
    if (account.status === 'Pending') {
      return [button('Approve', '', () => report(setStatus(account.id, 'Active'))),
        button('Reject', 'btn--light', () => openDelete(account))];
    }
    const del = button('Delete', '', () => openDelete(account));
    if (account.status === 'Deactivated') {
      return [button('Reactivate', 'btn--light', () => report(setStatus(account.id, 'Active'))), del];
    }
    // Active: Save role is enabled only when the select differs from the stored role.
    const save = button('Save role', 'btn--light', () => report(changeRole(account.id, roleSelect.value)));
    save.disabled = true;
    roleSelect.addEventListener('change', () => { save.disabled = roleSelect.value === account.role; });
    return [save, button('Deactivate', 'btn--light', () => report(setStatus(account.id, 'Deactivated'))), del];
  }

  function row(account, actor) {
    const isProtected = account.id === actor.id || account.role === 'superAdmin';
    const canChangeRole = !isProtected && account.status === 'Active';
    let roleCell = ROLE_LABEL[account.role] || account.role;
    let roleSelect = null;
    if (canChangeRole) {
      roleSelect = h('select', { 'aria-label': 'Role for ' + account.username },
        h('option', { value: 'user' }, 'User'), h('option', { value: 'admin' }, 'Administrator'));
      roleSelect.value = account.role;
      roleCell = roleSelect;
    }
    const status = account.status || 'Active';
    return h('tr', null,
      h('td', null, account.id), h('td', null, account.username), h('td', null, account.email),
      h('td', null, roleCell),
      h('td', null, h('span', { class: 'account-status account-status--' + status.toLowerCase() }, status)),
      h('td', null, reviewsOf(account.id).length),
      h('td', null, moviesOf(account.id).length),
      h('td', null, isProtected
        ? (account.id === actor.id ? 'Your account — protected' : 'Protected')
        : h('div', { class: 'user-actions' }, actionsFor(account, roleSelect))));
  }

  function render() {
    clear(tbody);
    const actor = Auth.currentUser();
    if (!actor) { window.location.replace(Utils.url('auth/login.html')); return; }
    const all = DB.getAll('users');
    const pendingCount = all.filter((u) => u.status === 'Pending').length;
    // Pending requests first, then by id.
    const shown = all.filter(matches)
      .sort((a, b) => Number(b.status === 'Pending') - Number(a.status === 'Pending') || a.id - b.id);

    qs('#user-count').textContent = plural(all.length, 'registered account') + ' · ' +
      plural(pendingCount, 'pending admin request') +
      (shown.length !== all.length ? ' · ' + shown.length + ' match the filters' : '');

    const totalPages = Math.max(1, Math.ceil(shown.length / PAGE_SIZE));
    const page = Utils.currentPage(totalPages);
    Utils.renderPager(pagination, page, totalPages);
    if (!shown.length) {
      tbody.appendChild(h('tr', null, h('td', { colspan: 8 }, 'No accounts match these filters.')));
      return;
    }
    shown.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).forEach((account) => tbody.appendChild(row(account, actor)));
  }

  // ---------- delete / reject dialog ----------
  qs('#cancel-user-delete').addEventListener('click', () => { pendingDelete = null; dialog.close(); });
  qs('#confirm-user-delete').addEventListener('click', () => {
    const result = deleteAccount(pendingDelete);
    pendingDelete = null;
    dialog.close();
    report(result);
  });

  // ---------- add an admin ----------
  const addForm = qs('#add-admin-form');
  const addMessage = qs('#add-admin-message');
  const field = {
    username: qs('#new-username'), email: qs('#new-email'),
    password: qs('#new-password'), confirm: qs('#new-confirm')
  };
  Utils.enableInlineErrors(addForm);
  const errorBox = (name) => qs('[data-error-for="' + field[name].id + '"]', addForm);
  function checkConfirm() {
    const mismatch = field.confirm.value !== '' && field.confirm.value !== field.password.value;
    field.confirm.setCustomValidity(mismatch ? 'Passwords do not match.' : '');
  }
  field.password.addEventListener('input', checkConfirm);
  field.confirm.addEventListener('input', checkConfirm);

  addForm.addEventListener('submit', (event) => {
    event.preventDefault();
    Utils.hideMessage(addMessage);
    checkConfirm();
    if (!addForm.checkValidity()) { addForm.reportValidity(); return; }
    // Auth.register validates everything again; called by the Super Admin it saves the admin as Active.
    const result = Auth.register({
      username: field.username.value, email: field.email.value,
      password: field.password.value, confirm: field.confirm.value, role: 'admin'
    });
    if (!result.ok) {
      Object.keys(result.errors).forEach((name) => {
        if (field[name]) errorBox(name).textContent = result.errors[name];
        else Utils.showMessage(addMessage, result.errors[name], 'error');
      });
      return;
    }
    addForm.reset();
    qs('#add-admin').open = false;
    report(ok('Admin account ' + result.user.username + ' created. They can log in now.'));
  });

  render();
})();
