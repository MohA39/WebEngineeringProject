from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Case, Count, IntegerField, Value, When
from django.shortcuts import redirect, render
from django.urls import reverse
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from . import services
from .decorators import guest_only, is_ajax, json_error, not_found, redirect_back, role_required, safe_url
from .forms import USERNAME_RULE, AddAdminForm, LoginForm, SignUpForm, UserFilterForm
from .models import User

SUPERADMIN = User.Role.SUPERADMIN
USERS_PAGE_SIZE = 6


@guest_only
def signup_view(request):
    # Bind on every POST, even an empty one, so "This field is required." shows up.
    form = SignUpForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        if user.status == User.Status.PENDING:
            messages.success(request, 'Admin account requested. You can log in once the Super Admin approves it.')
        else:
            messages.success(request, 'Account created. Log in to continue.')
        return redirect('login')
    return render(request, 'accounts/signup.html', {'form': form})


@guest_only
def login_view(request):
    form = LoginForm(request, data=request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        next_url = request.GET.get('next')
        # Only follow ?next= inside this site.
        if next_url and next_url.startswith('/') and not next_url.startswith('//'):
            return redirect(next_url)
        return redirect('home')
    return render(request, 'accounts/login.html', {'form': form})


@require_GET
def check_username(request):
    """Ajax #1: is this username free? Used live by the sign-up form and the Super Admin's
    'Add an admin' form. Only visitors and the Super Admin may ask (nobody else creates accounts).
    The answer is only a hint: the form checks everything again when it is submitted."""
    if not is_ajax(request):
        return json_error('This address is only for the sign-up form.', 400)
    if request.user.is_authenticated and not request.user.is_superadmin:
        return json_error("You don't create accounts, so you can't check usernames.", 403)
    username = request.GET.get('username', '').strip()
    try:
        USERNAME_RULE(username)
    except ValidationError as error:
        return JsonResponse({'ok': True, 'available': False, 'message': error.messages[0]})
    if User.objects.filter(username__iexact=username).exists():
        return JsonResponse({'ok': True, 'available': False, 'message': 'That username is already taken.'})
    return JsonResponse({'ok': True, 'available': True, 'message': f'“{username}” is available.'})


@require_POST  # logging out changes state, so it is a form button, never a plain link
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


# ---------- Super Admin: Manage users ----------

def manage_users_page(request, add_form=None):
    """The Manage users page. `add_form` is an 'Add an admin' form that failed, shown open with its errors."""
    filters = UserFilterForm(request.GET)
    accounts = (filters.filter(User.objects.all())
                .annotate(review_total=Count('reviews', distinct=True), movie_total=Count('movies', distinct=True),
                          waiting=Case(When(status=User.Status.PENDING, then=Value(0)), default=Value(1),
                                       output_field=IntegerField()))
                .order_by('waiting', 'id'))  # pending admin requests first
    page = Paginator(accounts, USERS_PAGE_SIZE).get_page(request.GET.get('page'))
    for account in page:
        account.protected = services.is_protected(request.user, account)
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'accounts/manage_users.html', {
        'filters': filters, 'page': page, 'page_query': params.urlencode(),
        'total': User.objects.count(), 'pending': User.objects.filter(status=User.Status.PENDING).count(),
        'add_form': add_form or AddAdminForm(), 'add_open': add_form is not None,
        'roles': [(User.Role.USER, 'User'), (User.Role.ADMIN, 'Administrator')],
    }, status=400 if add_form else 200)


@role_required(SUPERADMIN)
def manage_users(request):
    return manage_users_page(request)


@role_required(SUPERADMIN)
@require_POST
def user_add_admin(request):
    form = AddAdminForm(request.POST)
    if not form.is_valid():
        return manage_users_page(request, add_form=form)
    admin = form.save()
    messages.success(request, f'Admin account {admin.username} created. They can log in now.')
    return redirect_back(request, 'manage_users')


def run(request, action, *args):
    """Runs a services.* action and shows its message (or the reason it was refused)."""
    try:
        messages.success(request, action(request.user, *args))
    except services.NotAllowed as refusal:
        messages.error(request, str(refusal))
    return redirect_back(request, 'manage_users')


def account_or_404(request, pk):
    account = User.objects.filter(pk=pk).first()
    if account is None:
        return None, not_found(request, 'Account not found', "This account doesn't exist. It may have been deleted.",
                               'manage_users', 'Back to Manage users')
    return account, None


@role_required(SUPERADMIN)
@require_POST
def user_role(request, pk):
    account, missing = account_or_404(request, pk)
    return missing or run(request, services.change_role, account, request.POST.get('role', ''))


@role_required(SUPERADMIN)
@require_POST
def user_status(request, pk):
    account, missing = account_or_404(request, pk)
    return missing or run(request, services.set_status, account, request.POST.get('status', ''))


@role_required(SUPERADMIN)
def user_delete(request, pk):
    """GET: the confirm page (for a pending request it is 'Reject request'). POST: delete."""
    account, missing = account_or_404(request, pk)
    if missing:
        return missing
    if request.method == 'POST':
        return run(request, services.delete_account, account)
    if services.is_protected(request.user, account):
        messages.error(request, 'That account is protected and cannot be changed here.')
        return redirect('manage_users')
    return render(request, 'accounts/user_delete.html', {
        'account': account, 'reviews': account.reviews.count(), 'movies': account.movies.count(),
        'next': safe_url(request, request.GET.get('next', '')) or reverse('manage_users'),
    })
