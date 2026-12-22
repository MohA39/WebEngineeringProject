"""
Page guards, checked on the server for every request (Phase 2 did this in the browser with data-guard).

    @role_required('user')            normal users only
    @role_required('admin')           admins and the Super Admin
    @role_required('superadmin')      the Super Admin only
    @role_required('user', 'admin')   either
    @guest_only                       visitors only (login / sign-up); members are sent home

Requests sent by our scripts (fetch, see static/js/) get JSON instead of a page: a script can't
follow a redirect to the login page, so it gets {"ok": false, "message": ...} with 401 or 403.
"""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .models import User


def has_role(user, role):
    """True if the user has this role. The Super Admin also counts as an admin."""
    if not user.is_authenticated:
        return False
    if role == User.Role.ADMIN:
        return user.is_admin
    return user.role == role


def is_ajax(request):
    """True for requests sent by our scripts; they add this header to every fetch()."""
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def json_error(message, status, **extra):
    return JsonResponse({'ok': False, 'message': message, **extra}, status=status)


def deny(request, reason=None):
    """The 403 Access denied page (or JSON for a script), with an optional sentence saying why."""
    if is_ajax(request):
        return json_error(reason or "You don't have permission to do that.", 403)
    return render(request, 'accounts/access_denied.html', {'reason': reason}, status=403)


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                if is_ajax(request):
                    return json_error('Your session has ended. Log in again and retry.', 401)
                return redirect_to_login(request.get_full_path())  # login page, then back here
            if not any(has_role(request.user, role) for role in roles):
                return deny(request)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def guest_only(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return view(request, *args, **kwargs)
    return wrapper


def not_found(request, heading, text, back, back_label):
    """A friendly 404 page (e.g. 'Movie not found') with a link back to `back` (a URL name)."""
    return render(request, 'not_found.html', {'heading': heading, 'text': text, 'back': back,
                                               'back_label': back_label}, status=404)


def redirect_back(request, fallback):
    """After an action, go back to the page the form was sent from (its hidden `next` field),
    keeping that page's filters and page number. Links to other sites are ignored."""
    return redirect(safe_url(request, request.POST.get('next', '')) or fallback)


def safe_url(request, url):
    """`url` if it points to this site, otherwise '' (so ?next= can't send people elsewhere)."""
    return url if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}) else ''
