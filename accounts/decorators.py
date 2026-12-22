from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import redirect, render

from .models import User


def is_ajax(request):
    # our fetch() calls send this header (see static/js/ajax.js)
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def json_error(message, status):
    return JsonResponse({'ok': False, 'message': message}, status=status)


def deny(request, reason=None):
    if is_ajax(request):
        return json_error(reason or "You don't have permission to do that.", 403)
    return render(request, 'accounts/access_denied.html', {'reason': reason}, status=403)


def role_required(*roles):
    """Example: @role_required('user', 'admin'). The super admin also passes as an admin."""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                if is_ajax(request):
                    return json_error('Your session has ended. Log in again and retry.', 401)
                return redirect_to_login(request.get_full_path())
            if user.role in roles or (user.is_superadmin and User.Role.ADMIN in roles):
                return view(request, *args, **kwargs)
            return deny(request)
        return wrapper
    return decorator


def guest_only(view):
    """For login and sign up: logged in users go to the home page."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return view(request, *args, **kwargs)
    return wrapper


def not_found(request, heading, text, back, back_label):
    return render(request, 'not_found.html', {
        'heading': heading, 'text': text, 'back': back, 'back_label': back_label}, status=404)
