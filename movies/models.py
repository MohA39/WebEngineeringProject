from django.conf import settings
from django.core.validators import MinLengthValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Avg, Count, Q
from django.db.models.functions import Lower

GENRES = ['Comedy', 'Drama', 'Romance', 'Family', 'Thriller', 'Documentary', 'Science Fiction']


class MovieQuerySet(models.QuerySet):
    def with_ratings(self):
        # only approved reviews count in the average
        approved = Q(reviews__status='Approved')
        return self.annotate(avg_rating=Avg('reviews__rating', filter=approved),
                             review_count=Count('reviews', filter=approved))


class Movie(models.Model):
    title = models.CharField(max_length=100)
    genre = models.CharField(max_length=30, choices=[(g, g) for g in GENRES])
    release_year = models.PositiveSmallIntegerField(validators=[MinValueValidator(1888)])
    director = models.CharField(max_length=80, validators=[
        RegexValidator(r'^[A-Za-z .\-]+$', 'Letters, spaces, dots and hyphens only.')])
    description = models.TextField(max_length=1000, validators=[MinLengthValidator(20)])
    poster = models.ImageField(upload_to='posters/', blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, related_name='movies')

    objects = MovieQuerySet.as_manager()

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(Lower('title'), 'release_year', name='unique_movie_title_year'),
        ]

    def __str__(self):
        return f'{self.title} ({self.release_year})'

    def can_be_managed_by(self, user):
        # admins manage only the movies they added, the super admin manages all of them
        return user.is_superadmin or (user.is_admin and self.created_by_id == user.id)
