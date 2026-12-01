/* Super Admin: role changes and account deletion with review cascade. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { h, qs, clear } = Utils;
  const tbody = qs('#users-tbody');
  const message = qs('#page-message');
  const dialog = qs('#delete-user-dialog');
  let pendingDelete = null;

  function ensureSuperAdmin(targetId) {
    const actor = Auth.currentUser();
    const target = DB.getById('users', targetId);
    return actor && actor.role === 'superAdmin' && target && actor.id !== target.id && target.role !== 'superAdmin'
      ? target : null;
  }
  function changeRole(id, role) {
    const account = ensureSuperAdmin(id);
    if (!account || !['user', 'admin'].includes(role)) return { ok: false, message: 'Role change not permitted.' };
    return DB.update('users', id, { role })
      ? { ok: true, message: account.username + ' is now ' + role + '.' }
      : { ok: false, message: 'Failed to update account.' };
  }
  function deleteAccount(id) {
    const account = ensureSuperAdmin(id);
    if (!account) return { ok: false, message: 'Account deletion not permitted.' };
    if (!DB.remove('users', id)) return { ok: false, message: 'Could not delete account.' };
    const removed = DB.removeWhere('reviews', (r) => r.userId === Number(id));
    return { ok: true, message: 'Deleted ' + account.username + ' and ' + removed + ' associated reviews.' };
  }

  function render() {
    clear(tbody);
    const actor = Auth.currentUser();
    const users = DB.getAll('users');
    qs('#user-count').textContent = users.length + ' registered accounts';
    users.forEach((account) => {
      const protectedAccount = account.id === actor.id || account.role === 'superAdmin';
      const nReviews = DB.find('reviews', (r) => r.userId === account.id).length;
      const role = h('select', { 'aria-label': 'Role for ' + account.username, disabled: protectedAccount },
        h('option', { value: 'user' }, 'User'), h('option', { value: 'admin' }, 'Administrator'));
      if (account.role !== 'superAdmin') role.value = account.role;
      const update = h('button', { type: 'button', class: 'btn btn--small btn--light', disabled: protectedAccount }, 'Save role');
      const del = h('button', { type: 'button', class: 'btn btn--small', disabled: protectedAccount }, 'Delete');
      update.addEventListener('click', () => {
        const result = changeRole(account.id, role.value);
        Utils.showMessage(message, result.message, result.ok ? 'success' : 'error');
        render();
      });
      del.addEventListener('click', () => {
        pendingDelete = account.id;
        qs('#delete-user-title').textContent = 'Delete ' + account.username + '?';
        qs('#delete-user-warning').textContent = 'This deletes the account and all ' + nReviews +
          ' reviews written by them. This cannot be undone.';
        dialog.showModal();
      });
      tbody.appendChild(h('tr', null,
        h('td', null, account.id), h('td', null, account.username), h('td', null, account.email),
        h('td', null, protectedAccount ? account.role : role), h('td', null, nReviews),
        h('td', null, protectedAccount ? (account.id === actor.id ? 'Your account — protected' : 'Protected')
          : h('div', { class: 'user-actions' }, update, del))));
    });
  }
  qs('#cancel-user-delete').addEventListener('click', () => { pendingDelete = null; dialog.close(); });
  qs('#confirm-user-delete').addEventListener('click', () => {
    const result = deleteAccount(pendingDelete);
    pendingDelete = null;
    dialog.close();
    Utils.showMessage(message, result.message, result.ok ? 'success' : 'error');
    render();
  });
  render();
})();