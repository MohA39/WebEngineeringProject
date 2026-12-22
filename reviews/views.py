from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Value, When
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import deny, is_ajax, json_error, not_found, redirect_back, role_required
from accounts.models import User
from movies.models import Movie
from movies.views import movie_detail_page

from .forms import RejectForm, ReviewForm
from .models import Review

USER, ADMIN = User.Role.USER, User.Role.ADMIN  # ADMIN includes the Super Admin
QUEUE_PAGE_SIZE = 5
SAVED = 'Your review was saved as Pending for admin approval.'


def review_not_found(request):
    back = 'review_queue' if request.user.is_admin else 'my_reviews'
    return not_found(request, 'Review not found', "This review doesn't exist. It may have been deleted.",
                     back, 'Back to reviews')


def own_review(request, pk):
    """(review, None) if it exists and belongs to the user, else (None, the page to show instead)."""
    review = Review.objects.select_related('movie').filter(pk=pk).first()
    if review is None:
        return None, review_not_found(request)
    if review.user_id != request.user.id:
        return None, deny(request, 'You can only change your own reviews.')
    return review, None


# ---------- users: write, edit, delete, list their own ----------

@role_required(USER)
def review_submit(request):
    """The 'Write a review' page, and where the form on a movie's details page posts to."""
    fixed = Movie.objects.filter(pk=request.POST.get('fixed_movie') or 0).first()
    form = ReviewForm(request.POST if request.method == 'POST' else None, user=request.user, movie=fixed,
                      initial={'movie': request.GET.get('movie')})
    if form.is_valid():
        resubmitted = form.resubmitting
        form.save()
        messages.success(request, 'Your review was resubmitted for admin approval.' if resubmitted else SAVED)
        return redirect('my_reviews')
    if fixed:  # sent from the details page: show the errors there, under the movie
        return movie_detail_page(request, fixed.pk, review_form=form)
    return render(request, 'reviews/review_form.html', {'form': form, 'review': None})


@role_required(USER)
def review_edit(request, pk):
    review, refusal = own_review(request, pk)
    if refusal:
        return refusal
    was_rejected = review.status == Review.Status.REJECTED
    form = ReviewForm(request.POST if request.method == 'POST' else None, user=request.user, instance=review)
    if form.is_valid():
        form.save()
        messages.success(request, 'Your review was resubmitted for admin approval.' if was_rejected else SAVED)
        return redirect('my_reviews')
    return render(request, 'reviews/review_form.html', {'form': form, 'review': review})


@role_required(USER)
def review_delete(request, pk):
    review, refusal = own_review(request, pk)
    if refusal:
        return refusal
    if request.method == 'POST':
        review.delete()
        messages.success(request, 'Your review was deleted.')
        return redirect('my_reviews')
    return render(request, 'reviews/review_delete.html', {'review': review})


@role_required(USER)
def my_reviews(request):
    reviews = request.user.reviews.select_related('movie').order_by('-review_date', '-id')
    return render(request, 'reviews/my_reviews.html', {'reviews': reviews})


# ---------- admins: the review queue ----------

@role_required(ADMIN)
def review_queue(request):
    reviews = (Review.objects.select_related('movie', 'user')
               .annotate(waiting=Case(When(status=Review.Status.PENDING, then=Value(0)), default=Value(1),
                                      output_field=IntegerField()))
               .order_by('waiting', '-review_date', '-id'))  # Pending first, newest first
    page = Paginator(reviews, QUEUE_PAGE_SIZE).get_page(request.GET.get('page'))
    pending = Review.objects.filter(status=Review.Status.PENDING).count()
    return render(request, 'reviews/review_queue.html', {
        'page': page, 'page_query': '', 'pending': pending, 'total': reviews.count(),
        'reject_form': RejectForm(),
    })


def pending_review(request, pk):
    """(review, None) if it exists and is still Pending, else (None, the answer to send instead)."""
    review = Review.objects.select_related('movie', 'user').filter(pk=pk).first()
    if review is None or review.status != Review.Status.PENDING:
        text = 'This review does not exist or is no longer Pending. Reload the page to see the latest queue.'
        if is_ajax(request):  # e.g. another admin decided it a moment ago
            return None, json_error(text, 409)
        messages.error(request, text)
        return None, redirect_back(request, 'review_queue')
    return review, None


def decided(request, review, text):
    """The answer after a decision: JSON for the queue's script (Ajax #2), else back to the page."""
    if is_ajax(request):
        return JsonResponse({
            'ok': True, 'message': text,
            'review': {'id': review.pk, 'status': review.status, 'rejection_message': review.rejection_message},
            'pending': Review.objects.filter(status=Review.Status.PENDING).count(),
        })
    messages.success(request, text)
    return redirect_back(request, 'review_queue')


@role_required(ADMIN)
@require_POST
def review_approve(request, pk):
    review, refusal = pending_review(request, pk)
    if refusal:
        return refusal
    review.status = Review.Status.APPROVED
    review.rejection_message = ''
    review.save(update_fields=['status', 'rejection_message'])
    return decided(request, review, f'Review #{review.pk} approved.')


@role_required(ADMIN)
def review_reject(request, pk):
    """GET: the rejection page. POST (from that page or the queue): reject with a required reason."""
    review, refusal = pending_review(request, pk)
    if refusal:
        return refusal
    form = RejectForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        review.status = Review.Status.REJECTED
        review.rejection_message = form.cleaned_data['message']
        review.save(update_fields=['status', 'rejection_message'])
        return decided(request, review, f'Review #{review.pk} rejected. The user can read the reason in My reviews.')
    if is_ajax(request):
        return json_error('Please fix the rejection message.', 400, errors={'message': form.errors.get('message', [])})
    return render(request, 'reviews/review_reject.html', {'review': review, 'form': form})
