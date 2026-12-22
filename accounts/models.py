
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """Django's built-in user (username, hashed password, login) plus our role and status."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ADMIN = "admin", "Administrator"
        SUPERADMIN = "superadmin", "Super Admin"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PENDING = "pending", "Pending"
        DEACTIVATED = "deactivated", "Deactivated"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    @property
    def is_admin(self):
        """Admin pages are open to admins and the Super Admin."""
        return self.role in {self.Role.ADMIN, self.Role.SUPERADMIN}

    @property
    def is_superadmin(self):
        """Super Admin pages are open only to the Super Admin."""
        return self.role == self.Role.SUPERADMIN
    