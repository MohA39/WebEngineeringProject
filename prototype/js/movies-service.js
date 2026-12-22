/*
 * movies-service.js - everything about movies that more than one page needs.
 * Reads and writes only through DB (storage.js).
 */
const Movies = (() => {
  'use strict';
  const { h, normalize } = Utils;

  /** The genres offered in every genre select and in the home page categories. */
  const GENRES = ['Comedy', 'Drama', 'Romance', 'Family', 'Thriller', 'Documentary', 'Science Fiction'];

  const TAG_BY_GENRE = {
    'Comedy': 'tag--sand', 'Drama': 'tag--sky', 'Romance': 'tag--pink', 'Family': 'tag--mint',
    'Thriller': 'tag--red', 'Documentary': 'tag--sand', 'Science Fiction': 'tag--sky'
  };
  const tagClass = (genre) => 'tag ' + (TAG_BY_GENRE[genre] || 'tag--sand');

  const nextYear = () => new Date().getFullYear() + 1;

  /** Fills a <select> with the genres (keeps the first empty option if the select has one). */
  function fillGenreSelect(select, firstLabel) {
    if (select.options.length === 0 && firstLabel) select.appendChild(h('option', { value: '' }, firstLabel));
    GENRES.forEach((genre) => select.appendChild(h('option', { value: genre }, genre)));
  }

  // ---------- reviews of a movie (read only here; review pages own the writes) ----------

  const approvedReviews = (movieId) =>
    DB.find('reviews', (r) => r.movieId === Number(movieId) && r.status === 'Approved')
      .sort((a, b) => String(b.reviewDate).localeCompare(String(a.reviewDate)) || b.id - a.id);

  /** Average of the Approved ratings, recalculated from storage on every call. */
  function averageRating(movieId) {
    const approved = approvedReviews(movieId);
    if (approved.length === 0) return { average: null, count: 0 };
    const total = approved.reduce((sum, r) => sum + Number(r.rating), 0);
    return { average: Math.round((total / approved.length) * 10) / 10, count: approved.length };
  }

  /** "4.5 / 5 (2 reviews)" or "No ratings yet" */
  function ratingText(movieId) {
    const { average, count } = averageRating(movieId);
    if (average === null) return 'No ratings yet';
    return average + ' / 5 (' + count + (count === 1 ? ' review)' : ' reviews)');
  }

  // ---------- search ----------

  /**
   * filters: { id, title, genre, year, director } - empty values are ignored, the rest combine (AND).
   * title and director match part of the text, ignoring case.
   */
  function search(filters) {
    const f = filters || {};
    const has = (value) => value !== undefined && value !== null && String(value).trim() !== '';
    const title = normalize(f.title);
    const director = normalize(f.director);
    return DB.find('movies', (m) => {
      if (has(f.id) && Number(f.id) !== m.id) return false;
      if (title && normalize(m.title).indexOf(title) === -1) return false;
      if (has(f.genre) && normalize(m.genre) !== normalize(f.genre)) return false;
      if (has(f.year) && Number(f.year) !== m.releaseYear) return false;
      if (director && normalize(m.director).indexOf(director) === -1) return false;
      return true;
    });
  }

  // ---------- rules for saving ----------

  /** Another movie with the same title and release year (ignoring case)? Skips `exceptId`. */
  function isDuplicate(title, year, exceptId) {
    return DB.find('movies', (m) =>
      m.id !== exceptId && normalize(m.title) === normalize(title) && m.releaseYear === Number(year)
    ).length > 0;
  }

  /** Counts every review of the movie, whatever its status (used in the delete warning). */
  const reviewCount = (movieId) => DB.find('reviews', (r) => r.movieId === Number(movieId)).length;

  /** Admins manage (edit / delete) only the movies they created; the Super Admin manages every movie. */
  function canManage(movie, user) {
    const actor = user === undefined ? Auth.currentUser() : user;
    if (!movie || !actor) return false;
    if (actor.role === 'superAdmin') return true;
    return actor.role === 'admin' && movie.createdBy === actor.id;
  }

  /** Deletes the movie and all its reviews. Returns how many reviews went with it,
   *  or -1 if the movie does not exist or the current admin may not delete it. */
  function deleteWithReviews(movieId) {
    const id = Number(movieId);
    if (!canManage(DB.getById('movies', id))) return -1;
    const removed = DB.removeWhere('reviews', (r) => r.movieId === id);
    DB.remove('movies', id);
    return removed;
  }

  // ---------- poster ----------

  /** The poster <img> if the movie has one, otherwise a coloured block with its first letter. */
  function posterElement(movie) {
    if (movie.poster) {
      return h('img', { src: Utils.url(movie.poster), alt: 'Poster for ' + movie.title });
    }
    return h('div', { class: 'poster-placeholder', role: 'img', 'aria-label': 'No poster for ' + movie.title },
      h('span', null, movie.title.trim().charAt(0).toUpperCase()));
  }

  /** Username of the admin who created the movie. */
  function creatorName(movie) {
    const creator = movie && movie.createdBy ? DB.getById('users', movie.createdBy) : null;
    return creator ? creator.username : 'Unknown';
  }

  const POSTER_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
  const POSTER_MAX_BYTES = 3 * 1024 * 1024;
  const POSTER_MAX_WIDTH = 400;

  /**
   * Reads an image file, shrinks it to at most 400px wide and resolves with a JPEG data URL
   * (small enough for localStorage). Rejects with a readable message.
   */
  function readPoster(file) {
    return new Promise((resolve, reject) => {
      if (POSTER_TYPES.indexOf(file.type) === -1) { reject(new Error('The poster must be a JPG, PNG or WebP image.')); return; }
      if (file.size > POSTER_MAX_BYTES) { reject(new Error('The poster must be smaller than 3 MB.')); return; }
      const reader = new FileReader();
      reader.onerror = () => reject(new Error('The poster could not be read.'));
      reader.onload = () => {
        const img = new Image();
        img.onerror = () => reject(new Error('The poster is not a valid image.'));
        img.onload = () => {
          const scale = Math.min(1, POSTER_MAX_WIDTH / img.width);
          const canvas = document.createElement('canvas');
          canvas.width = Math.round(img.width * scale);
          canvas.height = Math.round(img.height * scale);
          const ctx = canvas.getContext('2d');
          ctx.fillStyle = '#fff';
          ctx.fillRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve(canvas.toDataURL('image/jpeg', 0.85));
        };
        img.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  return {
    GENRES, tagClass, nextYear, fillGenreSelect, creatorName, canManage, readPoster,
    approvedReviews, averageRating, ratingText,
    search, isDuplicate, reviewCount, deleteWithReviews, posterElement
  };
})();
