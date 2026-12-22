// Ajax 1: checks if the username is taken while the user is typing
// used in the sign up form and in the "Add an admin account" form

const usernameForm = document.querySelector('form[data-username-check]');
const usernameInput = usernameForm.querySelector('input[name="username"]');

const usernameNote = document.createElement('small');
usernameNote.className = 'username-status';
usernameInput.after(usernameNote);

let timer;

usernameInput.addEventListener('input', () => {
  clearTimeout(timer);
  usernameNote.textContent = '';
  if (usernameInput.value.trim()) {
    timer = setTimeout(checkUsername, 400); // wait until they stop typing
  }
});

async function checkUsername() {
  const username = usernameInput.value.trim();
  const url = usernameForm.dataset.usernameCheck + '?username=' + encodeURIComponent(username);
  const data = await sendAjax(url);

  if (usernameInput.value.trim() !== username) return; // they typed something else while waiting

  usernameNote.textContent = data.message;
  usernameNote.className = 'username-status username-status--' + (data.available ? 'ok' : 'error');
}
