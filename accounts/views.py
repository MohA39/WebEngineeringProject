from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.template.defaultfilters import pluralize
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from movies.models import Movie

from .decorators import guest_only, is_ajax, json_error, not_found, role_required
from .forms import USERNAME_RULE, AddAdminForm, LoginForm, SignUpForm, UserFilterForm
from .models import User

USERS_PER_PAGE = 6


@guest_only
def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            if user.status == User.Status.PENDING:
                messages.success(request, 'Admin account requested. You can log in once the Super Admin approves it.')
            else:
                messages.success(request, 'Account created. Log in to continue.')
            return redirect('login')
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})


@guest_only
def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            # go back to the page they wanted, but only if it is on our site
            next_url = request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts=[request.get_host()]):
                return redirect(next_url)
            return redirect('home')
    else:
        form = LoginForm(request)
    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


# Ajax: tells the sign up form if the username is free
@require_GET
def check_username(request):
    if not is_ajax(request):
        return json_error('This address is only for the sign-up form.', 400)
    if request.user.is_authenticated and not request.user.is_superadmin:
        return json_error("You don't create accounts, so you can't check usernames.", 403)

    username = request.GET.get('username', '').strip()
    available = False
    try:
        USERNAME_RULE(username)
        if User.objects.filter(username__iexact=username).exists():
            message = 'That username is already taken.'
        else:
            available = True
            message = f'“{username}” is available.'
    except ValidationError as error:
        message = error.messages[0]
    return JsonResponse({'ok': True, 'available': available, 'message': message})


# ---------- super admin ----------

def is_protected(user, account):
    # the super admin can't change their own account or another super admin
    return account == user or account.is_superadmin


def protected_error(request):
    messages.error(request, 'That account is protected and cannot be changed here.')
    return redirect('manage_users')


def account_not_found(request):
    return not_found(request, 'Account not found', "This account doesn't exist. It may have been deleted.",
                     'manage_users', 'Back to Manage users')


def hand_over_movies(account, new_owner):
    """Gives the account's movies to the super admin. Returns the text for the message."""
    count = Movie.objects.filter(created_by=account).update(created_by=new_owner)
    if count == 0:
        return ''
    return f' {count} movie{pluralize(count)} handed over to you.'


def manage_users_page(request, add_form=None):
    # add_form is only sent when adding an admin failed, to show its errors
    filters = UserFilterForm(request.GET)
    accounts = filters.filter(User.objects.all()).annotate(
        review_total=Count('reviews', distinct=True),
        movie_total=Count('movies', distinct=True),
    ).order_by('id')
    # pending requests first
    accounts = sorted(accounts, key=lambda account: account.status != User.Status.PENDING)
    page = Paginator(accounts, USERS_PER_PAGE).get_page(request.GET.get('page'))
    for account in page:
        account.protected = is_protected(request.user, account)

    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'accounts/manage_users.html', {
        'filters': filters,
        'page': page,
        'page_query': params.urlencode(),
        'total': User.objects.count(),
        'pending': User.objects.filter(status=User.Status.PENDING).count(),
        'add_form': add_form or AddAdminForm(),
        'add_open': add_form is not None,
        'roles': [(User.Role.USER, 'User'), (User.Role.ADMIN, 'Administrator')],
    }, status=400 if add_form else 200)


@role_required(User.Role.SUPERADMIN)
def manage_users(request):
    return manage_users_page(request)


@role_required(User.Role.SUPERADMIN)
@require_POST
def user_add_admin(request):
    form = AddAdminForm(request.POST)
    if not form.is_valid():
        return manage_users_page(request, add_form=form)
    admin = form.save()
    messages.success(request, f'Admin account {admin.username} created. They can log in now.')
    return redirect('manage_users')


@role_required(User.Role.SUPERADMIN)
@require_POST
def user_role(request, pk):
    account = User.objects.filter(pk=pk).first()
    if account is None:
        return account_not_found(request)
    if is_protected(request.user, account):
        return protected_error(request)

    role = request.POST.get('role')
    if role not in [User.Role.USER, User.Role.ADMIN]:
        messages.error(request, 'Choose User or Administrator.')
    elif account.status != User.Status.ACTIVE:
        messages.error(request, 'Only active accounts can change role.')
    elif account.role == role:
        messages.error(request, f'{account.username} is already {account.get_role_display()}.')
    else:
        with transaction.atomic():
            moved = hand_over_movies(account, request.user)
            account.role = role
            account.save()
        messages.success(request, f'{account.username} is now {account.get_role_display()}.{moved}')
    return redirect('manage_users')


@role_required(User.Role.SUPERADMIN)
@require_POST
def user_status(request, pk):
    account = User.objects.filter(pk=pk).first()
    if account is None:
        return account_not_found(request)
    if is_protected(request.user, account):
        return protected_error(request)

    old_status = account.status
    new_status = request.POST.get('status')
    # active -> deactivated, and pending or deactivated -> active
    allowed = User.Status.DEACTIVATED if old_status == User.Status.ACTIVE else User.Status.ACTIVE
    if new_status != allowed:
        messages.error(request, 'That status change is not allowed.')
        return redirect('manage_users')

    account.status = new_status
    account.save()
    if old_status == User.Status.PENDING:
        messages.success(request, f'{account.username}’s admin request was approved. They can log in now.')
    elif new_status == User.Status.ACTIVE:
        messages.success(request, f'{account.username} was reactivated.')
    else:
        messages.success(request, f'{account.username} was deactivated and can no longer log in.')
    return redirect('manage_users')


# also used to reject a pending admin request
@role_required(User.Role.SUPERADMIN)
def user_delete(request, pk):
    account = User.objects.filter(pk=pk).first()
    if account is None:
        return account_not_found(request)
    if is_protected(request.user, account):
        return protected_error(request)

    reviews = account.reviews.count()
    if request.method == 'POST':
        with transaction.atomic():
            moved = hand_over_movies(account, request.user)
            account.delete()
        if account.status == User.Status.PENDING:
            messages.success(request, f'{account.username}’s admin request was rejected and removed.')
        else:
            messages.success(request, f'Deleted {account.username} and {reviews} review{pluralize(reviews)}.{moved}')
        return redirect('manage_users')

    return render(request, 'accounts/user_delete.html', {
        'account': account,
        'reviews': reviews,
        'movies': account.movies.count(),
    })
