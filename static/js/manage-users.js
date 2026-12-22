/*
 * Manage users: "Save role" stays disabled until a different role is chosen (as in Phase 2).
 * Not Ajax - just a nicer button. Without JavaScript the button is always enabled and the
 * server answers "… is already User." if nothing changed.
 */
(() => {
  'use strict';
  document.querySelectorAll('select[name="role"][form]').forEach((select) => {
    const form = document.getElementById(select.getAttribute('form'));
    const save = form && form.querySelector('button');
    if (!save) return;
    const original = select.value;
    save.disabled = true;
    select.addEventListener('change', () => { save.disabled = select.value === original; });
  });
})();
