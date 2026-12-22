from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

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

    # the super admin can do everything an admin can
    @property
    def is_admin(self):
        return self.role in [self.Role.ADMIN, self.Role.SUPERADMIN]

    @property
    def is_superadmin(self):
        return self.role == self.Role.SUPERADMIN
