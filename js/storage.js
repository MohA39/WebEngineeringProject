/*
 * storage.js - the ONLY file that touches localStorage / sessionStorage.
 * Every other script goes through the DB object below.
 *
 *  - Each table is one localStorage key holding a JSON array (prefix: movieReview_).
 *  - Each table has a counter key (movieReview_<table>_nextId) so an id is never reused.
 *  - The login session lives in sessionStorage and is cleared on logout / tab close.
 *
 * Tables: users, movies, reviews
 */
const DB = (() => {
  'use strict';

  const PREFIX = 'movieReview_';
  const SESSION_KEY = PREFIX + 'session';
  const SEED_FLAG = PREFIX + 'seeded';

  const tableKey = (table) => PREFIX + table;
  const counterKey = (table) => PREFIX + table + '_nextId';

  // Access to the storage objects can throw (privacy modes, quota), so wrap every call.
  function read(kind, key) {
    try { return (kind === 'session' ? sessionStorage : localStorage).getItem(key); }
    catch (e) { return null; }
  }
  function write(kind, key, value) {
    try { (kind === 'session' ? sessionStorage : localStorage).setItem(key, value); return true; }
    catch (e) { return false; }
  }
  function erase(kind, key) {
    try { (kind === 'session' ? sessionStorage : localStorage).removeItem(key); }
    catch (e) { /* nothing to do */ }
  }

  // ---------- tables ----------

  /** Returns the array for a table. Empty array if nothing saved or the JSON is corrupted. */
  function getAll(table) {
    const raw = read('local', tableKey(table));
    if (raw === null) return [];
    try {
      const data = JSON.parse(raw);
      return Array.isArray(data) ? data : [];
    } catch (e) {
      return [];
    }
  }

  function saveAll(table, rows) {
    return write('local', tableKey(table), JSON.stringify(rows));
  }

  function getById(table, id) {
    const wanted = Number(id);
    return getAll(table).find((row) => row && row.id === wanted) || null;
  }

  /** The next free id: the counter, but never below max(existing ids) + 1. */
  function nextId(table) {
    let max = 0;
    getAll(table).forEach((row) => {
      if (row && typeof row.id === 'number' && row.id > max) max = row.id;
    });
    const stored = parseInt(read('local', counterKey(table)), 10);
    return Number.isNaN(stored) || stored <= max ? max + 1 : stored;
  }

  /** Assigns the next id, saves, returns the new record (or null if saving failed). */
  function insert(table, record) {
    const id = nextId(table);
    const row = Object.assign({}, record, { id });
    const rows = getAll(table);
    rows.push(row);
    if (!saveAll(table, rows)) return null;
    write('local', counterKey(table), String(id + 1));
    return row;
  }

  /** Merges `changes` into the record. The id can never change. Returns the record or null. */
  function update(table, id, changes) {
    const wanted = Number(id);
    const rows = getAll(table);
    const index = rows.findIndex((row) => row && row.id === wanted);
    if (index === -1) return null;
    rows[index] = Object.assign({}, rows[index], changes, { id: wanted });
    return saveAll(table, rows) ? rows[index] : null;
  }

  /** Removes one record. Returns true if something was removed. */
  function remove(table, id) {
    const wanted = Number(id);
    const rows = getAll(table);
    const kept = rows.filter((row) => !(row && row.id === wanted));
    if (kept.length === rows.length) return false;
    return saveAll(table, kept);
  }

  /** Removes every record the predicate matches (used for cascade deletes). Returns the count. */
  function removeWhere(table, predicate) {
    const rows = getAll(table);
    const kept = rows.filter((row) => !predicate(row));
    const removed = rows.length - kept.length;
    if (removed > 0) saveAll(table, kept);
    return removed;
  }

  /** Returns the records the predicate matches. Search uses this. */
  function find(table, predicate) {
    return getAll(table).filter(predicate);
  }

  // ---------- session (sessionStorage) ----------

  function getSession() {
    const raw = read('session', SESSION_KEY);
    if (raw === null) return null;
    try { return JSON.parse(raw); } catch (e) { return null; }
  }
  function setSession(session) { return write('session', SESSION_KEY, JSON.stringify(session)); }
  function clearSession() { erase('session', SESSION_KEY); }

  // ---------- starter data ----------
  // Runs once per browser. Gives every page something to show and the team accounts to test with.
  // Demo accounts:  admin / Admin1234   (admin)      sara_m / User1234   (user)

  function seedTable(table, rows) {
    if (getAll(table).length > 0) return;
    saveAll(table, rows);
    const max = rows.reduce((m, row) => Math.max(m, row.id), 0);
    write('local', counterKey(table), String(max + 1));
  }

  function seedIfNeeded() {
    if (read('local', SEED_FLAG) === 'yes') return;

    seedTable('users', [
      { id: 1, username: 'admin',   email: 'admin@reviewbook.com', password: 'Admin1234', role: 'admin', status: 'Active' },
      { id: 2, username: 'sara_m',  email: 'sara@example.com',     password: 'User1234',  role: 'user',  status: 'Active' },
      { id: 3, username: 'omar_k',  email: 'omar@example.com',     password: 'User1234',  role: 'user',  status: 'Active' },
      { id: 4, username: 'malak_a', email: 'malak@example.com',    password: 'User1234',  role: 'user',  status: 'Active' },
      { id: 5, username: 'user123', email: 'user123@example.com',  password: 'User1234',  role: 'user',  status: 'Active' },
      { id: 6, username: 'nour_admin', email: 'nour@example.com',  password: 'Admin1234', role: 'admin', status: 'Pending' }
    ]);

    const movie = (id, title, genre, releaseYear, director, description, poster) => {
      const row = { id, title, genre, releaseYear, director, description, createdBy: 1 };
      if (poster) row.poster = poster;
      return row;
    };
    seedTable('movies', [
      movie(1, 'The Breakfast Club', 'Comedy', 1985, 'John Hughes',
        'Five high-school students from different social circles spend a Saturday in detention together. As the day unfolds, they discover that the labels placed on them do not tell their whole stories.',
        'assets/The breakfast club.jpg'),
      movie(2, '10 Things I Hate About You', 'Romance', 1999, 'Gil Junger',
        'At a Seattle high school, a complicated dating rule sets off a chain of unexpected relationships. What begins as a plan turns into a story about independence, vulnerability, and first love.',
        'assets/10 things i hate about you.jpg'),
      movie(3, 'The Princess Diaries', 'Family', 2001, 'Garry Marshall',
        'Mia Thermopolis is navigating school and friendships when she learns that she is heir to a royal throne. Between etiquette lessons and difficult decisions, she has to figure out what kind of person she wants to become.',
        'assets/The Princess Diaries.jpg'),
      movie(4, 'Tune in for Love', 'Romance', 2019, 'Jung Ji-woo',
        'In 1990s South Korea, Mi-soo and Hyun-woo build a connection that is repeatedly interrupted by circumstances beyond their control. Across the years, they try to hold on to a love shaped by timing and change.',
        'assets/Tune In For Love.jpg'),
      movie(5, 'Inception', 'Science Fiction', 2010, 'Christopher Nolan',
        'A thief who steals secrets through dream-sharing technology is offered a chance to have his past erased in exchange for planting an idea in a target\'s mind.'),
      movie(6, 'Arrival', 'Science Fiction', 2016, 'Denis Villeneuve',
        'A linguist is recruited by the military to communicate with alien visitors whose arrival has set the whole world on edge.'),
      movie(7, 'Parasite', 'Thriller', 2019, 'Bong Joon-ho',
        'A poor family schemes its way into the lives of a wealthy household, with consequences nobody saw coming.'),
      movie(8, 'Gone Girl', 'Thriller', 2014, 'David Fincher',
        'On his fifth wedding anniversary, a man becomes the prime suspect when his wife suddenly disappears.'),
      movie(9, 'Forrest Gump', 'Drama', 1994, 'Robert Zemeckis',
        'A kind-hearted man from Alabama drifts through several decades of American history, often by accident.'),
      movie(10, 'The Shawshank Redemption', 'Drama', 1994, 'Frank Darabont',
        'A banker convicted of murder forms an unlikely friendship in prison while quietly planning his future.'),
      movie(11, 'Toy Story', 'Family', 1995, 'John Lasseter',
        'A cowboy doll feels threatened when a flashy space ranger toy becomes the new favourite in the bedroom.'),
      movie(12, 'Superbad', 'Comedy', 2007, 'Greg Mottola',
        'Two high-school friends try to make the most of their last chance to party before graduation.'),
      movie(13, 'Free Solo', 'Documentary', 2018, 'Jimmy Chin and Elizabeth Chai Vasarhelyi',
        'Climber Alex Honnold prepares to scale the face of El Capitan without ropes or safety gear.'),
      movie(14, 'The Notebook', 'Romance', 2004, 'Nick Cassavetes',
        'A young couple from different backgrounds fall in love one summer, and years later their story is read aloud.')
    ]);

    const review = (id, userId, movieId, rating, comment, reviewDate, status, rejectionMessage) => ({
      id, userId, movieId, rating, comment, reviewDate, status, rejectionMessage: rejectionMessage || ''
    });
    seedTable('reviews', [
      review(1, 2, 2, 4, 'The dialogue is sharp and funny, and the two leads have great chemistry. The ending is a little rushed, but it is still one of my favourite teen romances.', '2026-10-28', 'Pending'),
      review(2, 3, 1, 5, 'A film about five people who finally stop performing for each other. The library scene is the heart of it, and it still feels real today.', '2026-10-27', 'Pending'),
      review(3, 5, 3, 1, 'Boring. Nothing happens.', '2026-10-26', 'Pending'),
      review(4, 4, 4, 4, 'A quiet, bittersweet love story. The small moments say more than the dialogue, and the 1990s setting is beautifully done.', '2026-10-03', 'Approved'),
      review(5, 4, 1, 5, 'Five teenagers who could not be more different end up sharing the most honest conversation of their year. I rewatch it whenever I need a reminder that labels never tell the whole story.', '2026-10-12', 'Approved'),
      review(6, 3, 2, 5, 'The witty dialogue makes it fun, but the characters are what make it memorable.', '2026-10-15', 'Approved'),
      review(7, 4, 3, 4, 'A sweet coming-of-age story about learning to believe in yourself.', '2026-10-18', 'Approved'),
      review(8, 2, 3, 2, 'Not for me.', '2026-10-20', 'Rejected',
        'Your review is too short to publish. Please explain your rating in a few sentences and submit it again.')
    ]);

    write('local', SEED_FLAG, 'yes');
  }

  seedIfNeeded();

  // Creates the single super admin account once. It can't be made through the sign-up form,
  // which only offers the two roles in the assignment (user / admin).
  function seedSuperAdminOnce() {
    const flag = PREFIX + 'superAdminSeeded';
    if (read('local', flag) === 'yes') return;
    const already = getAll('users').some((u) => u.role === 'superAdmin');
    if (already) { write('local', flag, 'yes'); return; }
    const created = insert('users', {
      username: 'superadmin', email: 'superadmin@reviewbook.com',
      password: 'Super1234', role: 'superAdmin', status: 'Active'
    });
    if (created) write('local', flag, 'yes');
  }
  seedSuperAdminOnce();

  // Accounts saved before the status field existed count as Active.
  getAll('users').forEach((u) => {
    if (!u.status) update('users', u.id, { status: 'Active' });
  });

  return { getAll, getById, insert, update, remove, removeWhere, find, getSession, setSession, clearSession };
})();
