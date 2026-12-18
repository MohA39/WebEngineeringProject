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
    description: qs('#description'),
    createdBy: qs('#created-by'),
    poster: qs('#poster'),
    removePoster: qs('#poster-remove')
  };
  const posterPreview = qs('#poster-preview');
  const removeRow = qs('#poster-remove-row');
  const admin = Auth.currentUser();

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
    if (!Movies.canManage(editing)) {
      form.hidden = true;
      qs('#edit-banner').hidden = true;
      Utils.showMessage(message, 'You can edit only the movies you added. This one belongs to ' +
        Movies.creatorName(editing) + '.', 'error');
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
  f.createdBy.value = editing ? Movies.creatorName(editing) : admin.username;

  function showPreview(movie) {
    Utils.clear(posterPreview);
    posterPreview.appendChild(Movies.posterElement(movie));
    posterPreview.hidden = false;
  }
  if (editing && editing.poster) {
    showPreview(editing);
    removeRow.hidden = false;
  }
  f.poster.addEventListener('change', () => {
    const file = f.poster.files[0];
    f.poster.setCustomValidity('');
    if (!file) {
      if (editing && editing.poster) showPreview(editing); else posterPreview.hidden = true;
      return;
    }
    Movies.readPoster(file).then((dataUrl) => {
      showPreview({ title: f.title.value || 'New movie', poster: dataUrl });
      if (f.removePoster) f.removePoster.checked = false;
    }).catch((error) => {
      f.poster.setCustomValidity(error.message);
      f.poster.reportValidity();
      posterPreview.hidden = true;
    });
  });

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

  form.addEventListener('submit', async (event) => {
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

    const file = f.poster.files[0];
    if (file) {
      try {
        data.poster = await Movies.readPoster(file);
      } catch (error) {
        Utils.showMessage(message, error.message, 'error');
        return;
      }
    } else if (editing && f.removePoster && f.removePoster.checked) {
      data.poster = '';
    }

    let saved;
    if (mode === 'edit') {
      if (!Movies.canManage(DB.getById('movies', editingId))) {
        Utils.showMessage(message, 'You are not allowed to edit this movie.', 'error');
        return;
      }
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
