# Review Book — Phase 3 (Django)

A movie review site. Visitors browse the home page, users rate and review movies, admins add
movies and moderate reviews, and the Super Admin manages every account.

Built with Django 4.2 and SQLite. No Django admin, no JavaScript or CSS libraries: the pages use
our own CSS from Phase 2 and a few small plain-JavaScript files.

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # demo accounts, 14 movies and 8 reviews
python manage.py runserver
```

Then open http://127.0.0.1:8000/.

- `python manage.py seed_demo --reset` deletes everything and loads the demo data again.
- `python manage.py test` runs the automated tests.

### Demo accounts

| Username | Password | Role | Status |
|---|---|---|---|
| `superadmin` | `Super1234` | Super Admin | Active |
| `admin` | `Admin1234` | Administrator (owns all 14 movies) | Active |
| `nour_admin` | `Admin1234` | Administrator | Pending (waiting for approval) |
| `sara_m`, `omar_k`, `malak_a`, `user123` | `User1234` | User | Active |

## Roles and what each one sees

| | Navbar | Can do |
|---|---|---|
| **Visitor** | Home, Log in, Sign up | See the home page; sign up (an admin sign-up waits for approval). |
| **User** | Movies, Write a review, My reviews | Browse and search movies, read approved reviews, write one review per movie, edit or delete their own reviews, resubmit a rejected one. |
| **Admin** | Manage movies, Add movie, Review queue | Add movies; edit and delete the movies **they** added; approve or reject reviews. |
| **Super Admin** | Manage users + the admin links | Everything an admin can do, for every movie; approve admin requests, change roles, deactivate, reactivate and delete accounts, add admins. |

Every rule is checked on the server, for every request; the pages only hide buttons that don't
apply. All forms are validated by Django (required fields, lengths, formats, duplicates).

## Ajax (bonus)

Two features use Ajax with the browser's own `fetch`, no libraries. Both work without
JavaScript too, as normal forms.

On the server, each Ajax request:

- checks that the user is logged in and has the right role. It answers with JSON: **401** if
  the session has ended, **403** if the role is wrong;
- validates the data again, the same way as the normal form.

On the page, any failure shows an error message: no connection, a server error, a refused
request or invalid data.

The shared helper is `static/js/ajax.js`. Every request sends the header
`X-Requested-With: XMLHttpRequest`, so the server knows to answer with JSON instead of a page.

### 1. Live username check (Sign up, and the Super Admin's "Add an admin account")

- **Files:** `static/js/username-check.js`; server: `check_username` in `accounts/views.py`.
- **Request:** `GET /check-username/?username=<text>`, sent 0.4 s after the user stops typing.
- **Server checks:**
  - only visitors and the Super Admin may ask, since nobody else creates accounts. Others get
    403;
  - the username format: 3–20 letters, digits or `_`;
  - whether the username is already taken, ignoring capitals.
- **Answer:** `{"ok": true, "available": true|false, "message": "..."}`. The message appears in
  green or red under the username box.

| Scenario | What the user sees |
|---|---|
| Types a free username, e.g. `lina_22` | “lina_22” is available. (green) |
| Types `SARA_M` (taken, any capitals) | That username is already taken. (red) |
| Types `a!` | Use 3-20 letters, digits or underscores. (red) |
| Server can't be reached | Could not reach the server. Check your connection and try again. |
| A logged-in user or admin calls the address | 403 with an error message |

The check is only a hint: the form checks everything again on submit, so a username taken in
the meantime is still refused.

### 2. Approve / reject reviews without reloading (Review queue)

- **Files:** `static/js/review-queue.js`; server: `review_approve` and `review_reject` in
  `reviews/views.py`.
- **Requests:**
  - `POST /reviews/<id>/approve/`
  - `POST /reviews/<id>/reject/` with `message`

  Each request sends the form's CSRF token.
- **Server checks:**
  - the user is an admin or the Super Admin;
  - the review exists and is still Pending;
  - a rejection has a reason of 1–300 characters.
- **Answer:**
  `{"ok": true, "message": "...", "review": {"id", "status", "rejection_message"}, "pending": <count>}`.
  The page updates just that review's card and the "N pending" count.

| Scenario | What the admin sees |
|---|---|
| Clicks **Approve** | The card's badge turns to Approved, its buttons disappear, “Review #17 approved.” and the pending count drops by one. |
| Opens **Reject**, writes a reason, confirms | The badge turns to Rejected, the reason appears on the card and the count drops. |
| Confirms a rejection with an empty reason | “A rejection message is required.” under the box; nothing is saved (400). |
| Another admin already decided that review | “This review does not exist or is no longer Pending…” (409); nothing changes. |
| Session ended or account deactivated meanwhile | “Your session has ended. Log in again and retry.” (401) |
| A user (not an admin) sends the request | 403, nothing changes |
| Server can't be reached | Could not reach the server. Check your connection and try again. |

There is also a small non-Ajax script, `static/js/manage-users.js`. It keeps **Save role**
disabled until a different role is chosen.

## Project layout

| Folder | What it holds |
|---|---|
| `accounts/` | The user model (role and status) and the sign-up and login forms. Also: the page guards (`decorators.py`), the middleware that logs out deactivated accounts, the Manage users rules (`services.py`) and the navbar/footer links for each role (`navigation.py`). |
| `movies/` | The movie model, the browse/search/details pages and add/edit/delete with ownership checks. Also: the poster upload and the `seed_demo` command. |
| `reviews/` | The review model and the review pages: write/edit/resubmit/delete, My reviews and the review queue. |
| `reviewbook/` | The project settings, the URLs and the home page with the admin dashboards. |
| `templates/`, `static/` | The HTML templates, the Phase 2 CSS and the scripts above. |
