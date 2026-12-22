/* Review business rules. Storage is always accessed through DB not localStorage.
 * The UI hides inaccessible controls, but these functions also check the current role/owner.
 */
const Reviews = (() => {
  'use strict';
  const STATUSES = ['Pending', 'Approved', 'Rejected'];
  const all = () => DB.getAll('reviews');
  const byId = (id) => DB.getById('reviews', id);
  const forMovie = (movieId) => DB.find('reviews', (r) => r.movieId === Number(movieId));
  const mine = (userId) => DB.find('reviews', (r) => r.userId === Number(userId))
    .sort((a, b) => String(b.reviewDate).localeCompare(String(a.reviewDate)) || b.id - a.id);
  const existing = (userId, movieId) => DB.find('reviews',
    (r) => r.userId === Number(userId) && r.movieId === Number(movieId))[0] || null;

  function validate(rating, comment) {
    const score = Number(rating);
    if (!Number.isInteger(score) || score < 1 || score > 5) return 'Choose a rating from 1 to 5.';
    const text = String(comment || '').trim();
    if (text.length < 10 || text.length > 500) return 'Your review must contain 10 to 500 characters.';
    return '';
  }

  // Add, edit or resubmit the logged-in user's review.
  // Editing a published review sends it back to Pending for moderation.
  function save({ movieId, rating, comment, reviewId = null }) {
    const user = Auth.currentUser();
    if (!user || user.role !== 'user') return { ok: false, message: 'Only signed-in users can write reviews.' };
    const movie = DB.getById('movies', movieId);
    if (!movie) return { ok: false, message: 'Movie not found.' };
    const error = validate(rating, comment);
    if (error) return { ok: false, message: error };
    const clean = { rating: Number(rating), comment: String(comment).trim(),
      reviewDate: Utils.todayISO(), status: 'Pending', rejectionMessage: '' };
    let target = null;
    if (reviewId !== null && reviewId !== undefined && reviewId !== '') {
      target = byId(reviewId);
      if (!target || target.userId !== user.id || target.movieId !== movie.id)
        return { ok: false, message: 'You can edit only your own review of this movie.' };
    } else {
      target = existing(user.id, movie.id);
      if (target && target.status !== 'Rejected')
        return { ok: false, message: 'You already reviewed this movie. Use My reviews to edit it.' };
    }
    const row = target
      ? DB.update('reviews', target.id, clean)
      : DB.insert('reviews', Object.assign({ userId: user.id, movieId: movie.id }, clean));
    if (!row) return { ok: false, message: 'Could not save the review. Check browser storage.' };
    return { ok: true, review: row, resubmitted: !!target };
  }

  function removeOwn(reviewId) {
    const user = Auth.currentUser();
    const review = byId(reviewId);
    if (!user || user.role !== 'user' || !review || review.userId !== user.id)
      return { ok: false, message: 'You may delete only your own reviews.' };
    return DB.remove('reviews', review.id)
      ? { ok: true } : { ok: false, message: 'Unable to delete that review.' };
  }

  function decide(reviewId, decision, message = '') {
    const user = Auth.currentUser();
    if (!Auth.hasRole(user, 'admin')) return { ok: false, message: 'Admin access required.' };
    const review = byId(reviewId);
    if (!review || review.status !== 'Pending')
      return { ok: false, message: 'Only Pending reviews may be approved or rejected.' };
    if (decision !== 'Approved' && decision !== 'Rejected')
      return { ok: false, message: 'Choose Approve or Reject.' };
    const reason = String(message).trim();
    if (decision === 'Rejected' && !reason)
      return { ok: false, message: 'A rejection message is required.' };
    if (reason.length > 300) return { ok: false, message: 'Rejection message must be at most 300 characters.' };
    const updated = DB.update('reviews', review.id,
      { status: decision, rejectionMessage: decision === 'Rejected' ? reason : '' });
    return updated ? { ok: true, review: updated } : { ok: false, message: 'Could not save the decision.' };
  }

  return { STATUSES, all, byId, forMovie, mine, existing, validate, save, removeOwn, decide };
})();