from django.contrib import messages
from django.contrib.auth import logout

from .models import User


class ActiveAccountMiddleware:
    """Logs out a user if the super admin deactivates them while they are logged in."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated and user.status != User.Status.ACTIVE:
            logout(request)
            messages.error(request, 'Your account is no longer active. Contact the Super Admin.')
        return self.get_response(request)
