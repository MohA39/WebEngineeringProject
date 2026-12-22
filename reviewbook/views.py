from django.db.models import Count, F
from django.shortcuts import render
from django.urls import reverse

from accounts.models import User
from accounts.navigation import link
from movies.models import GENRES, Movie
from reviews.models import Review

GENRE_BLURBS = {
    'Comedy': 'Live, laugh, haha..',
    'Drama': 'Get ready for lots of crying',
    'Romance': 'Lighthearted and fun',
    'Family': 'Comfort films to enjoy together.',
    'Thriller': 'Twists, mysteries, and edge-of-your-seat moments.',
    'Documentary': 'Rules broken, hearts cracked open.',
    'Science Fiction': 'The unexpected, odd and many more',
}


def home(request):
    """Home page. Everything comes from the database: genre counts, the three best-rated films,
    and for admins a dashboard of counts (the Super Admin also sees members and pending requests)."""
    user = request.user
    is_admin = user.is_authenticated and user.is_admin
    login_link = link('Log in', 'login')

    def for_members(url_name, query=''):
        # Visitors are sent to the login page; pages not built yet fall back to login too.
        target = link('', url_name, query=query) if user.is_authenticated else None
        return (target or login_link)['url']

    # Genre tiles: one count query for all genres.
    counts = dict(Movie.objects.values_list('genre').annotate(n=Count('id')))
    genres = [{'name': g, 'blurb': GENRE_BLURBS.get(g, 'Explore this genre.'), 'count': counts.get(g, 0),
               'url': for_members('movie_list', f'?genre={g}')} for g in GENRES]

    # Featured: best average of *approved* ratings first, films without ratings last.
    featured = Movie.objects.with_ratings().order_by(F('avg_rating').desc(nulls_last=True), 'id')[:3]
    for movie in featured:
        movie.url = reverse('movie_detail', args=[movie.pk]) if user.is_authenticated else login_link['url']

    manage = link('', 'manage_movies') if is_admin else None
    context = {'genres': genres, 'featured': featured, 'is_admin': is_admin,
               'browse_url': for_members('movie_list'),
               'write_url': for_members('review_submit'),
               # Admins' "See all" opens Manage movies (once step 5 adds it).
               'see_all_url': manage['url'] if manage else ('' if is_admin else for_members('movie_list'))}

    if is_admin:
        by_status = dict(Review.objects.values_list('status').annotate(n=Count('id')))
        pending = by_status.get(Review.Status.PENDING, 0)
        stats = [('Movies', Movie.objects.count()), ('Pending reviews', pending),
                 ('Approved reviews', by_status.get(Review.Status.APPROVED, 0)),
                 ('Rejected reviews', by_status.get(Review.Status.REJECTED, 0))]
        links = [link('Review queue' + (f' ({pending})' if pending else ''), 'review_queue'),
                 link('Manage movies', 'manage_movies'), link('Add a movie', 'movie_add')]
        if pending and links[0]:
            links[0]['primary'] = True
        if user.is_superadmin:
            requests = User.objects.filter(status=User.Status.PENDING).count()
            stats += [('Members', User.objects.exclude(role=User.Role.SUPERADMIN).count()),
                      ('Pending admin requests', requests)]
            users_link = link('Manage users' + (f' ({requests} to approve)' if requests else ''), 'manage_users',
                              query='?status=pending' if requests else '')
            if users_link and requests:
                users_link['primary'] = True
            links.append(users_link)
        context.update(stats=stats, dashboard_links=[item for item in links if item])

    return render(request, 'home.html', context)
