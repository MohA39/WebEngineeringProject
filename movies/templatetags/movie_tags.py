from django import template
from django.template.defaultfilters import pluralize

register = template.Library()

GENRE_COLORS = {
    'Comedy': 'tag--sand', 'Drama': 'tag--sky', 'Romance': 'tag--pink', 'Family': 'tag--mint',
    'Thriller': 'tag--red', 'Documentary': 'tag--sand', 'Science Fiction': 'tag--sky',
}


@register.filter
def genre_tag(genre):
    return 'tag ' + GENRE_COLORS.get(genre, 'tag--sand')


@register.filter
def stars(rating):
    full = round(rating)
    return '★' * full + '☆' * (5 - full)


@register.simple_tag
def rating_text(movie):
    if movie.avg_rating is None:
        return 'No ratings yet'
    average = f'{round(movie.avg_rating, 1):g}'  # :g shows 4 instead of 4.0
    return f'{average} / 5 ({movie.review_count} review{pluralize(movie.review_count)})'
