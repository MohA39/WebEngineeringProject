from django.db.models import Count
from django.shortcuts import render

from accounts.models import User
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
    user = request.user

    # top 3 movies, the ones without ratings come last
    featured = Movie.objects.with_ratings().order_by('-avg_rating', 'id')[:3]
    context = {'featured': featured, 'is_admin': user.is_authenticated and user.is_admin}

    if context['is_admin']:
        pending_reviews = Review.objects.filter(status=Review.Status.PENDING).count()
        stats = [
            ('Movies', Movie.objects.count()),
            ('Pending reviews', pending_reviews),
            ('Approved reviews', Review.objects.filter(status=Review.Status.APPROVED).count()),
            ('Rejected reviews', Review.objects.filter(status=Review.Status.REJECTED).count()),
        ]
        if user.is_superadmin:
            pending_admins = User.objects.filter(status=User.Status.PENDING).count()
            stats.append(('Members', User.objects.exclude(role=User.Role.SUPERADMIN).count()))
            stats.append(('Pending admin requests', pending_admins))
            context['pending_admins'] = pending_admins
        context['pending_reviews'] = pending_reviews
        context['stats'] = stats
    else:
        # how many movies each genre has
        counts = dict(Movie.objects.values_list('genre').annotate(Count('id')))
        context['genres'] = [{'name': genre, 'blurb': GENRE_BLURBS[genre], 'count': counts.get(genre, 0)}
                             for genre in GENRES]

    return render(request, 'home.html', context)
