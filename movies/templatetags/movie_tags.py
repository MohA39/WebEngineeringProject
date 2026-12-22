"""Template helpers for movies.  {% load movie_tags %}  then  {{ movie.genre|genre_tag }}"""
from django import template

register = template.Library()

# Same colours as Phase 2 (movies-service.js).
TAG_BY_GENRE = {
    'Comedy': 'tag--sand', 'Drama': 'tag--sky', 'Romance': 'tag--pink', 'Family': 'tag--mint',
    'Thriller': 'tag--red', 'Documentary': 'tag--sand', 'Science Fiction': 'tag--sky',
}


@register.filter
def genre_tag(genre):
    """CSS classes for a genre label, e.g. 'tag tag--pink'."""
    return 'tag ' + TAG_BY_GENRE.get(genre, 'tag--sand')


@register.filter
def stars(rating):
    """'★★★★☆' for a rating, rounded to a whole star like Phase 2."""
    n = max(0, min(5, round(float(rating or 0))))
    return '★' * n + '☆' * (5 - n)


@register.simple_tag
def rating_text(movie):
    """'4.5 / 5 (2 reviews)' or 'No ratings yet'. Needs a movie from Movie.objects.with_ratings()."""
    if movie.avg_rating is None:
        return 'No ratings yet'
    average = f'{round(movie.avg_rating, 1):g}'
    return f'{average} / 5 ({movie.review_count} review{"" if movie.review_count == 1 else "s"})'
