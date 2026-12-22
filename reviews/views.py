from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import deny, is_ajax, json_error, not_found, role_required
from accounts.models import User

from .forms import RejectForm, ReviewForm
from .models import Review

REVIEWS_PER_PAGE = 5


def get_review(pk):
    return Review.objects.select_related('movie', 'user').filter(pk=pk).first()


def review_not_found(request):
    return not_found(request, 'Review not found', "This review doesn't exist. It may have been deleted.",
                     'my_reviews', 'Back to reviews')


# ---------- users ----------

@role_required(User.Role.USER)
def review_submit(request):
    if request.method == 'POST':
        form = ReviewForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your review was saved as Pending for admin approval.')
            return redirect('my_reviews')
    else:
        # ?movie=3 selects the movie when they come from its details page
        form = ReviewForm(request.user, initial={'movie': request.GET.get('movie')})
    return render(request, 'reviews/review_form.html', {'form': form})


@role_required(User.Role.USER)
def review_edit(request, pk):
    review = get_review(pk)
    if review is None:
        return review_not_found(request)
    if review.user != request.user:
        return deny(request, 'You can only change your own reviews.')
    if request.method == 'POST':
        form = ReviewForm(request.user, request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your review was saved as Pending for admin approval.')
            return redirect('my_reviews')
    else:
        form = ReviewForm(request.user, instance=review)
    return render(request, 'reviews/review_form.html', {'form': form, 'review': review})


@role_required(User.Role.USER)
def review_delete(request, pk):
    review = get_review(pk)
    if review is None:
        return review_not_found(request)
    if review.user != request.user:
        return deny(request, 'You can only change your own reviews.')
    if request.method == 'POST':
        review.delete()
        messages.success(request, 'Your review was deleted.')
        return redirect('my_reviews')
    return render(request, 'reviews/review_delete.html', {'review': review})


@role_required(User.Role.USER)
def my_reviews(request):
    reviews = request.user.reviews.select_related('movie')
    return render(request, 'reviews/my_reviews.html', {'reviews': reviews})


# ---------- admins ----------

@role_required(User.Role.ADMIN)
def review_queue(request):
    reviews = Review.objects.select_related('movie', 'user')
    # pending reviews first
    reviews = sorted(reviews, key=lambda review: review.status != Review.Status.PENDING)
    page = Paginator(reviews, REVIEWS_PER_PAGE).get_page(request.GET.get('page'))
    return render(request, 'reviews/review_queue.html', {
        'page': page,
        'pending': Review.objects.filter(status=Review.Status.PENDING).count(),
        'total': Review.objects.count(),
    })


def not_pending(request):
    # happens if another admin already approved or rejected it
    text = 'This review does not exist or is no longer Pending. Reload the page to see the latest queue.'
    if is_ajax(request):
        return json_error(text, 409)
    messages.error(request, text)
    return redirect('review_queue')


def decision_done(request, review, text):
    # Ajax gets JSON to update the card, a normal form goes back to the queue
    if is_ajax(request):
        return JsonResponse({
            'ok': True,
            'message': text,
            'review': {'id': review.pk, 'status': review.status, 'rejection_message': review.rejection_message},
            'pending': Review.objects.filter(status=Review.Status.PENDING).count(),
        })
    messages.success(request, text)
    return redirect('review_queue')


@role_required(User.Role.ADMIN)
@require_POST
def review_approve(request, pk):
    review = get_review(pk)
    if review is None or review.status != Review.Status.PENDING:
        return not_pending(request)
    review.status = Review.Status.APPROVED
    review.save()
    return decision_done(request, review, f'Review #{review.pk} approved.')


@role_required(User.Role.ADMIN)
def review_reject(request, pk):
    review = get_review(pk)
    if review is None or review.status != Review.Status.PENDING:
        return not_pending(request)
    if request.method == 'POST':
        form = RejectForm(request.POST)
        if form.is_valid():
            review.status = Review.Status.REJECTED
            review.rejection_message = form.cleaned_data['message']
            review.save()
            return decision_done(request, review,
                                 f'Review #{review.pk} rejected. The user can read the reason in My reviews.')
        if is_ajax(request):
            return json_error(form.errors['message'][0], 400)
    else:
        form = RejectForm()
    return render(request, 'reviews/review_reject.html', {'review': review, 'form': form})
