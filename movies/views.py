from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.template.defaultfilters import pluralize

from accounts.decorators import deny, not_found, role_required
from accounts.models import User
from reviews.models import Review

from .forms import MovieForm, MovieSearchForm
from .models import GENRES, Movie

MOVIES_PER_PAGE = 6


def get_movie(pk):
    return Movie.objects.with_ratings().filter(pk=pk).first()


def movie_not_found(request):
    back = 'manage_movies' if request.user.is_admin else 'movie_list'
    return not_found(request, 'Movie not found', "This movie doesn't exist. It may have been removed.",
                     back, 'Back to movies')


# ---------- users ----------

# the Movies page and the Search page show the same list
def show_movies(request, search_page):
    form = MovieSearchForm(request.GET)
    movies = form.filter(Movie.objects.with_ratings()).order_by('id')
    page = Paginator(movies, MOVIES_PER_PAGE).get_page(request.GET.get('page'))

    used_filters = [name for name in form.fields if form.cleaned_data.get(name)]
    selected_genre = form.cleaned_data.get('genre', '')
    if used_filters == ['genre']:
        heading = f'{selected_genre} movies'
    elif used_filters:
        heading = 'Search results'
    else:
        heading = 'All movies'

    # keep the filters in the page links
    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'movies/movie_list.html', {
        'form': form,
        'page': page,
        'page_query': params.urlencode(),
        'genres': GENRES,
        'selected_genre': selected_genre,
        'heading': heading,
        'is_filtered': bool(used_filters),
        'total': Movie.objects.count(),
        'search_page': search_page,
    })


@role_required(User.Role.USER)
def movie_list(request):
    return show_movies(request, search_page=False)


@role_required(User.Role.USER)
def movie_search(request):
    return show_movies(request, search_page=True)


@role_required(User.Role.USER, User.Role.ADMIN)
def movie_detail(request, pk):
    movie = get_movie(pk)
    if movie is None:
        return movie_not_found(request)
    return render(request, 'movies/movie_detail.html', {
        'movie': movie,
        'can_manage': movie.can_be_managed_by(request.user),
        'reviews': movie.reviews.filter(status=Review.Status.APPROVED).select_related('user'),
        'my_review': movie.reviews.filter(user=request.user).first(),
    })


# ---------- admins ----------

@role_required(User.Role.ADMIN)
def manage_movies(request):
    movies = Movie.objects.select_related('created_by')
    page = Paginator(movies, MOVIES_PER_PAGE).get_page(request.GET.get('page'))
    for movie in page:
        movie.mine = movie.can_be_managed_by(request.user)
    return render(request, 'movies/manage_movies.html', {'page': page})


@role_required(User.Role.ADMIN)
def movie_add(request):
    if request.method == 'POST':
        form = MovieForm(request.POST, request.FILES)
        if form.is_valid():
            movie = form.save(commit=False)
            movie.created_by = request.user
            movie.save()
            messages.success(request, f'“{movie.title}” was added.')
            return redirect('manage_movies')
    else:
        form = MovieForm()
    return render(request, 'movies/movie_form.html', {'form': form})


@role_required(User.Role.ADMIN)
def movie_edit(request, pk):
    movie = get_movie(pk)
    if movie is None:
        return movie_not_found(request)
    if not movie.can_be_managed_by(request.user):
        return deny(request, 'You can only edit the movies you added. The Super Admin can edit all of them.')
    if request.method == 'POST':
        form = MovieForm(request.POST, request.FILES, instance=movie)
        if form.is_valid():
            form.save()
            messages.success(request, f'“{movie.title}” was updated.')
            return redirect('manage_movies')
        movie = get_movie(pk)  # the form changed the movie, so get the saved one again
    else:
        form = MovieForm(instance=movie)
    return render(request, 'movies/movie_form.html', {'form': form, 'editing': movie})


@role_required(User.Role.ADMIN)
def movie_delete(request, pk):
    movie = get_movie(pk)
    if movie is None:
        return movie_not_found(request)
    if not movie.can_be_managed_by(request.user):
        return deny(request, 'You can only delete the movies you added. The Super Admin can delete all of them.')
    review_total = movie.reviews.count()
    if request.method == 'POST':
        if movie.poster:
            movie.poster.delete(save=False)  # deletes the image file
        movie.delete()
        messages.success(request, f'“{movie.title}” was deleted together with '
                                  f'{review_total} review{pluralize(review_total)}.')
        return redirect('manage_movies')
    return render(request, 'movies/movie_delete.html', {'movie': movie, 'review_total': review_total})
