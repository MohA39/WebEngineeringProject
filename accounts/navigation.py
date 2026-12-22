"""
The navbar and footer links for each role (the PDF asks for a different navbar for visitors,
users and admins). Registered in settings as a context processor, so every template gets
`nav_links` and `footer_columns`.

A link whose page isn't built yet is skipped, so the menus grow as the steps add pages.
"""
from django.urls import NoReverseMatch, reverse

from .models import User

GUEST = 'guest'

# label, url name
NAV = {
    User.Role.USER: [('Movies', 'movie_list'), ('Write a review', 'review_submit'), ('My reviews', 'my_reviews')],
    User.Role.ADMIN: [('Manage movies', 'manage_movies'), ('Add movie', 'movie_add'), ('Review queue', 'review_queue')],
    User.Role.SUPERADMIN: [('Manage users', 'manage_users'), ('Manage movies', 'manage_movies'),
                           ('Add movie', 'movie_add'), ('Review queue', 'review_queue')],
}

# column title, [(label, url name)]
FOOTER = {
    GUEST: [('Explore', [('Home', 'home')]),
            ('Account', [('Log in', 'login'), ('Sign up', 'signup')])],
    User.Role.USER: [('Explore', [('Home', 'home'), ('All movies', 'movie_list'), ('Search', 'movie_search')]),
                     ('Account', [('Write a review', 'review_submit'), ('My reviews', 'my_reviews')])],
    User.Role.ADMIN: [('Explore', [('Home', 'home')]),
                      ('Admin', [('Manage movies', 'manage_movies'), ('Add movie', 'movie_add'),
                                 ('Review queue', 'review_queue')])],
    User.Role.SUPERADMIN: [('Explore', [('Home', 'home')]),
                           ('Admin', [('Manage users', 'manage_users'), ('Manage movies', 'manage_movies'),
                                      ('Add movie', 'movie_add'), ('Review queue', 'review_queue')])],
}


def link(label, url_name, current=None, query=''):
    """{'label', 'url', 'current'} for a named page, or None if that page doesn't exist yet."""
    try:
        url = reverse(url_name)
    except NoReverseMatch:
        return None
    return {'label': label, 'url': url + query, 'current': url_name == current}


def role_key(user):
    return user.role if user.is_authenticated else GUEST


def navigation(request):
    key = role_key(request.user)
    current = request.resolver_match.url_name if request.resolver_match else None
    nav_links = [link(label, name, current) for label, name in NAV.get(key, [])]
    footer_columns = []
    for title, links in FOOTER.get(key, FOOTER[GUEST]):
        built = [item for item in (link(label, name) for label, name in links) if item]
        if built:
            footer_columns.append({'title': title, 'links': built})
    return {'nav_links': [item for item in nav_links if item], 'footer_columns': footer_columns}
