from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from accounts.decorators import deny, not_found, role_required
from accounts.models import User
from reviews.forms import ReviewForm
from reviews.models import Review

from .forms import MovieForm, MovieSearchForm
from .models import GENRES, Movie

PAGE_SIZE = 6
USER, ADMIN = User.Role.USER, User.Role.ADMIN  # ADMIN includes the Super Admin


def query_without(request, *names):
    """The current ?query string minus some keys, for links that change one thing (page, genre)."""
    params = request.GET.copy()
    for name in names:
        params.pop(name, None)
    return params.urlencode()


def get_movie(request, pk):
    """The movie with its rating, or None (the caller then shows the 'not found' page)."""
    return Movie.objects.with_ratings().select_related('created_by').filter(pk=pk).first()


def movie_not_found(request):
    back = 'manage_movies' if request.user.is_admin else 'movie_list'
    return not_found(request, 'Movie not found', "This movie doesn't exist. It may have been removed.",
                     back, 'Back to movies')


# ---------- users: browse and search ----------

def browse(request, search_page):
    """Shared by the Movies page and the Search results page: filters, genre chips, 6 per page."""
    form = MovieSearchForm(request.GET)
    results = form.filter(Movie.objects.with_ratings()).order_by('id')  # a fixed order, so pages never repeat a movie
    page = Paginator(results, PAGE_SIZE).get_page(request.GET.get('page'))
    selected = form.cleaned_data.get('genre', '')
    others = query_without(request, 'genre', 'page')
    chips = [{'label': g or 'All genres', 'active': g == selected,
              'query': '&'.join(part for part in [others, f'genre={g}' if g else ''] if part)}
             for g in [''] + GENRES]

    only_genre = selected and not any(form.cleaned_data.get(n) for n in form.fields if n != 'genre')
    heading = f'{selected} movies' if only_genre else ('Search results' if form.is_filtered else 'All movies')
    return render(request, 'movies/movie_list.html', {
        'form': form, 'page': page, 'chips': chips, 'heading': heading,
        'is_filtered': form.is_filtered, 'total': Movie.objects.count(),
        'page_query': query_without(request, 'page'), 'search_page': search_page,
    })


@role_required(USER)
def movie_list(request):
    return browse(request, search_page=False)


@role_required(USER)
def movie_search(request):
    return browse(request, search_page=True)


# ---------- users and admins: one movie ----------

@role_required(USER, ADMIN)
def movie_detail(request, pk):
    return movie_detail_page(request, pk)


def movie_detail_page(request, pk, review_form=None):
    """The details page. Users also get their review: its status, or the form to write/resubmit it.
    `review_form` is a form that failed validation, so its errors show under the movie."""
    movie = get_movie(request, pk)
    if movie is None:
        return movie_not_found(request)
    context = {'movie': movie, 'can_manage': movie.can_be_managed_by(request.user),
               'reviews': movie.reviews.filter(status=Review.Status.APPROVED).select_related('user')}
    if request.user.role == USER:
        mine = movie.reviews.filter(user=request.user).first()
        context['my_review'] = mine
        if mine is None or mine.status == Review.Status.REJECTED:
            context['review_form'] = review_form or ReviewForm(user=request.user, movie=movie, instance=mine)
    return render(request, 'movies/movie_detail.html', context, status=400 if review_form else 200)


# ---------- admins: manage, add, edit, delete ----------

@role_required(ADMIN)
def manage_movies(request):
    movies = Movie.objects.select_related('created_by')
    page = Paginator(movies, PAGE_SIZE).get_page(request.GET.get('page'))
    for movie in page:
        movie.mine = movie.can_be_managed_by(request.user)
    return render(request, 'movies/manage_movies.html', {'page': page, 'page_query': query_without(request, 'page')})


@role_required(ADMIN)
def movie_add(request):
    form = MovieForm(request.POST if request.method == 'POST' else None, request.FILES or None)
    if form.is_valid():
        movie = form.save(commit=False)
        movie.created_by = request.user  # set on the server, never taken from the form
        movie.save()
        messages.success(request, f'“{movie.title}” was added.')
        return redirect('manage_movies')
    return render(request, 'movies/movie_form.html', {'form': form, 'editing': None})


@role_required(ADMIN)
def movie_edit(request, pk):
    movie = get_movie(request, pk)
    if movie is None:
        return movie_not_found(request)
    if not movie.can_be_managed_by(request.user):
        return deny(request, 'You can only edit the movies you added. The Super Admin can edit all of them.')
    form = MovieForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=movie)
    if form.is_valid():
        form.save()
        messages.success(request, f'“{movie.title}” was updated.')
        return redirect('manage_movies')
    # A failed form has already put the unsaved values on `movie`, so show the stored movie instead.
    return render(request, 'movies/movie_form.html', {'form': form, 'editing': get_movie(request, pk)})


@role_required(ADMIN)
@require_http_methods(['GET', 'POST'])
def movie_delete(request, pk):
    movie = get_movie(request, pk)
    if movie is None:
        return movie_not_found(request)
    if not movie.can_be_managed_by(request.user):
        return deny(request, 'You can only delete the movies you added. The Super Admin can delete all of them.')
    review_total = movie.reviews.count()  # every status, as the warning says
    if request.method == 'POST':
        title = movie.title
        if movie.poster:
            movie.poster.delete(save=False)
        movie.delete()  # its reviews go with it (on_delete=CASCADE)
        messages.success(request, f'“{title}” was deleted together with {review_total} '
                                  f'review{"" if review_total == 1 else "s"}.')
        return redirect('manage_movies')
    return render(request, 'movies/movie_delete.html', {'movie': movie, 'review_total': review_total})
