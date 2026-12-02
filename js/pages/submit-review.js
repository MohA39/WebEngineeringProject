/* Dedicated review form. Can edit with ?reviewId= or preselect a movie with ?movieId=. */
(() => {
  'use strict';
  if (!Auth.ready) return;
  ReviewForm.render(Utils.qs('#review-form-mount'), {
    reviewId: Utils.getParam('reviewId'), movieId: Utils.getParam('movieId')
  });
})();
