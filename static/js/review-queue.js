// Ajax 2: approve or reject a review without reloading the page

const queueMessage = document.getElementById('queue-message');
const pendingCount = document.getElementById('pending-count');

document.querySelectorAll('.decision-form').forEach((form) => {
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    sendDecision(form);
  });
});

async function sendDecision(form) {
  const card = form.closest('.review-card');
  const cardError = card.querySelector('[role="alert"]');
  const buttons = card.querySelectorAll('button');

  buttons.forEach((button) => { button.disabled = true; });
  const data = await sendAjax(form.action, { method: 'POST', body: new FormData(form) });
  buttons.forEach((button) => { button.disabled = false; });

  if (!data.ok) {
    showMessage(cardError, data.message, 'error');
    return;
  }

  cardError.hidden = true;
  updateCard(card, data.review);
  pendingCount.textContent = data.pending;
  showMessage(queueMessage, data.message, 'success');
}

function updateCard(card, review) {
  const badge = card.querySelector('.status');
  badge.textContent = review.status;
  badge.className = 'status status--' + review.status.toLowerCase();

  card.querySelector('.review-actions').remove();
  card.querySelector('.rejection-inline').remove();

  if (review.status === 'Rejected') {
    const note = document.createElement('div');
    note.className = 'rejection-note';
    note.textContent = 'Reason: ' + review.rejection_message;
    card.append(note);
  }
}
