from django.conf import settings
from django.core.validators import (MaxLengthValidator, MaxValueValidator,
                                    MinLengthValidator, MinValueValidator)
from django.db import models
from django.utils import timezone


class Review(models.Model):
    class Status(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        APPROVED = 'Approved', 'Approved'
        REJECTED = 'Rejected', 'Rejected'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(validators=[MinLengthValidator(10), MaxLengthValidator(500)])
    review_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    rejection_message = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['-review_date', '-id']
        constraints = [  # one review per user per movie
            models.UniqueConstraint(fields=['user', 'movie'], name='one_review_per_user_per_movie'),
        ]

    def __str__(self):
        return f'{self.user} on {self.movie}: {self.status}'