/*
 * Ajax #2 - approve or reject reviews in the review queue without reloading the page.
 * The Approve and Reject forms still work as normal forms without JavaScript; here we send
 * them with fetch instead and update just that review's card and the pending count.
 * The server checks again that you are an admin and that the review is still Pending.
 */
(() => {
  'use strict';
  const message = document.getElementById('queue-message');
  const pendingCount = document.getElementById('pending-count');
  if (!message) return;

  function statusBadge(card, status) {
    const badge = card.querySelector('.status');
    badge.textContent = status;
    badge.className = 'status status--' + status.toLowerCase();
  }

  function showDecision(card, review) {
    statusBadge(card, review.status);
    card.querySelectorAll('.review-actions, .rejection-inline').forEach((el) => el.remove());
    if (review.status === 'Rejected') {
      const note = document.createElement('div');
      note.className = 'rejection-note';
      const label = document.createElement('strong');
      label.textContent = 'Reason: ';
      note.append(label, review.rejection_message); // text only, never HTML
      card.appendChild(note);
    }
  }

  /** A message box inside the card, so an error shows where the admin clicked. */
  function cardMessage(card) {
    let box = card.querySelector('.card-message');
    if (!box) {
      box = document.createElement('p');
      box.className = 'card-message';
      box.setAttribute('role', 'alert');
      card.appendChild(box);
    }
    return box;
  }

  function fieldError(form, text) {
    let error = form.querySelector('.field-error');
    if (!error) {
      error = document.createElement('span');
      error.className = 'field-error';
      form.querySelector('textarea').insertAdjacentElement('afterend', error);
    }
    error.textContent = text;
  }

  document.querySelectorAll('form[data-ajax="decide"]').forEach((form) => {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const card = form.closest('.review-card');
      const buttons = card.querySelectorAll('button');
      buttons.forEach((b) => { b.disabled = true; });

      const result = await Ajax.postForm(form);

      buttons.forEach((b) => { b.disabled = false; });
      if (!result.ok) {
        const errors = result.data.errors && result.data.errors.message;
        if (errors && errors.length) fieldError(form, errors[0]);
        Ajax.show(message, result.data.message, 'error');
        Ajax.show(cardMessage(card), result.data.message, 'error');
        return;
      }
      const old = card.querySelector('.card-message');
      if (old) old.remove();
      showDecision(card, result.data.review);
      pendingCount.textContent = result.data.pending;
      Ajax.show(message, result.data.message, 'success');
    });
  });
})();
