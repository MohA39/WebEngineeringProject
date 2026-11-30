# Phase 2 - work split (Movie Review, Project 2)

Deadline: 02_12_2026. Submit `LeaderID_2_TAName_2.zip` with the cover page.

## Rules both people follow
- Plain HTML/CSS/JS. All scripts are external files in `js/` (page scripts in `js/pages/`). No inline handlers, no logic in `<script>` blocks.
- Only `js/storage.js` touches localStorage/sessionStorage. Use `DB.getAll / getById / insert / update / remove / removeWhere / find`.
- Every page loads: `storage.js, utils.js, auth.js, navbar.js, footer.js` (+ its own scripts). Navbar and footer are mount points: `<header class="navbar" id="site-navbar">` and `<footer class="footer" id="site-footer">`.
- Guard a page with `data-guard` on `<html>` (`user`, `admin`, `user,admin`, `guest`). Page scripts start with `if (!Auth.ready) return;`.
- Build DOM with `Utils.h(...)` (text is never injected as HTML). Form errors: `Utils.enableInlineErrors(form)`.
- Review statuses are `Pending | Approved | Rejected`.

## Person 1 - foundation + auth + movies (DONE in this branch)
- `storage.js` (tables, counters, session, starter data), `utils.js`, `auth.js` (register, login, logout, guards, roles), `navbar.js`, `footer.js`, `movies-service.js`
- Pages: sign-up, login, access-denied, movies list + search + search-results, movie details (fields, average rating, Approved reviews), manage movies (View/Edit/Delete + dialog), add movie, edit movie, delete movie
- Wired navbar/footer/guards into every page; removed the 3 static navbars and `components/`

## Person 2 - depends on Person 1, then the final additions
1. `js/reviews-service.js` + review pages
   - rules: new review = Pending; one review per user per movie unless the old one is Rejected; edit/delete own only (check inside the function); resubmitting a Rejected review -> Pending and clears the message; accept/reject only on Pending; reject needs a message
   - `reviews/submit-review.html`, `my-reviews.html` (status, rejection message, edit/resubmit, delete), `admin-reviews.html` (Accept/Reject + message box, `required` on Reject), `reject-review.html`
   - review form inside `#review-form-mount` on the movie details page (rating 1-5, comment `required minlength=10 maxlength=500`); the mount already exists, details reads `data-movie-id`
2. Home (`index.html`): featured films and genre tiles from storage, role-aware buttons
3. Phase 1 additions
   - Categories: genre tiles on home link to `movies/movies.html?genre=<Genre>` (list already reads `?genre=`; genres are in `Movies.GENRES`); add category chips on the list
   - Pagination: in `render()` of `js/pages/movies-list.js` slice `results`; keep filters in the URL with `?page=`; 14 movies are seeded so page size 6 gives 3 pages
   - Super admin: role `superAdmin` (seed one account). Hooks already in place: `ALSO_COUNTS_AS` and `HOME_BY_ROLE` in `auth.js`, `LINKS` in `navbar.js`, columns in `footer.js`. New page for managing users/admins (change role, delete user and their reviews, never delete yourself)
4. Last: cover page, full click-through test, zip

## Assumptions made (Person 1)
- Movies pages are user-only as the PDF says, so guests see only Home / Log in / Sign up. Admin may open movie details (the "View" button), without the review form.
- "Category" = genre. Movie ID is system-generated (no ID field on Add).
- Posters are optional. The 4 Phase 1 movies keep theirs, new movies get a letter placeholder.
- `delete-movie.html` is kept (Phase 1 page) and works with `?id=`; the list also deletes through a dialog.

## Test accounts (starter data)
`admin / Admin1234` (admin) - `sara_m`, `omar_k`, `malak_a`, `user123` / `User1234` (users)
