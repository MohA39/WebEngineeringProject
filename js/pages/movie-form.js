/*
 * movie-form.js - add-movie.html (data-mode="add") and edit-movie.html (data-mode="edit", ?id=).
 * HTML5 attributes handle required/length/pattern; this file adds what HTML can't:
 * release year max = next year, duplicate title + year (ignoring case), blank-only text.
 */
(() => {
  'use strict';
  if (!Auth.ready) return;
  const { qs } = Utils;

  const form = qs('#movie-form');
  const mode = form.dataset.mode;
  const message = qs('#form-message');
  const f = {
    title: qs('#title'),
    genre: qs('#genre'),
    year: qs('#release-year'),
    director: qs('#director'),
    description: qs('#description')
  };

  Movies.fillGenreSelect(f.genre);
  f.year.max = String(Movies.nextYear());
  Utils.enableInlineErrors(form);

  let editing = null;
  if (mode === 'edit') {
    const idParam = Utils.getParam('id');
    editing = /^\d+$/.test(idParam || '') ? DB.getById('movies', idParam) : null;
    if (!editing) {
      form.hidden = true;
      qs('#edit-banner').hidden = true;
      Utils.showMessage(message, 'This movie could not be found. It may have been deleted.', 'error');
      return;
    }
    qs('#movie-id').value = editing.id;
    f.title.value = editing.title;
    f.genre.value = editing.genre;
    f.year.value = editing.releaseYear;
    f.director.value = editing.director;
    f.description.value = editing.description;
    const banner = qs('#edit-banner');
    banner.textContent = '';
    banner.append('You are editing an existing movie: ');
    banner.appendChild(Utils.h('strong', null, editing.title));
    banner.append(' (ID ' + editing.id + ')');
    banner.hidden = false;
  }
  const editingId = editing ? editing.id : null;

  function checkTitle() {
    let problem = '';
    if (f.title.value !== '' && f.title.value.trim() === '') {
      problem = 'The title can\u2019t be only spaces.';
    } else if (f.title.value.trim() !== '' && f.year.value !== '' && Movies.isDuplicate(f.title.value, f.year.value, editingId)) {
      problem = 'A movie with this title and release year already exists.';
    }
    f.title.setCustomValidity(problem);
  }
  function checkDescription() {
    const tooShort = f.description.value !== '' && f.description.value.trim().length < 20;
    f.description.setCustomValidity(tooShort ? 'The description needs at least 20 characters (not counting spaces at the ends).' : '');
  }
  function checkDirector() {
    f.director.setCustomValidity(f.director.value !== '' && f.director.value.trim() === '' ? 'The director can\u2019t be only spaces.' : '');
  }

  f.title.addEventListener('input', checkTitle);
  f.year.addEventListener('input', () => {
    checkTitle();
    // the title's message belongs to the title field, so refresh it when the year changes
    const box = qs('[data-error-for="title"]', form);
    if (box && box.textContent && f.title.checkValidity()) box.textContent = '';
  });
  f.description.addEventListener('input', checkDescription);
  f.director.addEventListener('input', checkDirector);

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    checkTitle();
    checkDescription();
    checkDirector();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const data = {
      title: f.title.value.trim(),
      genre: f.genre.value,
      releaseYear: Number(f.year.value),
      director: f.director.value.trim(),
      description: f.description.value.trim()
    };
    if (Movies.GENRES.indexOf(data.genre) === -1) {
      Utils.showMessage(message, 'Choose one of the listed genres.', 'error');
      return;
    }

    let saved;
    if (mode === 'edit') {
      saved = DB.update('movies', editingId, data);
    } else {
      data.createdBy = Auth.currentUser().id;
      saved = DB.insert('movies', data);
    }
    if (!saved) {
      Utils.showMessage(message, 'Could not save the movie. Browser storage may be full or blocked.', 'error');
      return;
    }
    window.location.href = Utils.url('movies/manage-movies.html?notice=' + (mode === 'edit' ? 'updated' : 'added'));
  });
})();
