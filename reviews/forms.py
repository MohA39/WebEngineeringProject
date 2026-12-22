"""
Review forms, checked on the server.

Rules carried over from Phase 2 (reviews-service.js):
  * a rating from 1 to 5 and a comment of 10-500 characters (spaces at the ends don't count);
  * one review per user per movie: a Pending or Approved review is edited from My reviews,
    while writing again about a movie whose review was Rejected resubmits that review;
  * every save (new, edited or resubmitted) goes back to Pending, so an admin checks it again.
"""
from django import forms
from django.utils import timezone

from movies.models import Movie

from .models import Review


class MovieChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, movie):
        return f'{movie.title} ({movie.release_year})'


class ReviewForm(forms.ModelForm):
    movie = MovieChoiceField(queryset=Movie.objects.all(), empty_label='Choose a movie...')
    rating = forms.TypedChoiceField(
        coerce=int, label='Your rating (1 = poor, 5 = excellent)',
        choices=[('', 'Choose your rating...')] + [(n, f'{n} / 5') for n in range(1, 6)])

    class Meta:
        model = Review
        fields = ['movie', 'rating', 'comment']
        labels = {'comment': 'Your review'}
        help_texts = {'comment': 'Required: 10 to 500 characters.'}
        widgets = {'comment': forms.Textarea(attrs={
            'rows': 6, 'maxlength': 500, 'placeholder': 'What did you think of the story and characters?'})}

    def __init__(self, *args, user, movie=None, **kwargs):
        """`movie` fixes the movie (the details page, or editing); otherwise the user picks one."""
        super().__init__(*args, **kwargs)
        self.user = user
        self.fixed_movie = movie or (self.instance.movie if self.instance.pk else None)
        if self.fixed_movie:
            del self.fields['movie']

    def clean(self):
        data = super().clean()
        movie = self.fixed_movie or data.get('movie')
        if movie and not self.instance.pk:
            existing = Review.objects.filter(user=self.user, movie=movie).first()
            if existing and existing.status != Review.Status.REJECTED:
                message = (f'You already have a {existing.status} review for this movie. '
                           'Edit it from My reviews, or choose another movie.')
                self.add_error('movie' if 'movie' in self.fields else None, message)
            elif existing:
                self.instance = existing  # a rejected review: this save resubmits it
        return data

    @property
    def resubmitting(self):
        return self.instance.pk is not None and self.instance.status == Review.Status.REJECTED

    def save(self, commit=True):
        review = super().save(commit=False)
        review.user = self.user
        if self.fixed_movie:
            review.movie = self.fixed_movie
        review.status = Review.Status.PENDING  # every change is checked again by an admin
        review.rejection_message = ''
        review.review_date = timezone.localdate()
        if commit:
            review.save()
        return review


class RejectForm(forms.Form):
    message = forms.CharField(
        label='Rejection reason', max_length=300,
        help_text='A rejection message is mandatory (maximum 300 characters).',
        error_messages={'required': 'A rejection message is required.'},
        widget=forms.Textarea(attrs={'rows': 4, 'maxlength': 300,
                                     'placeholder': 'Explain what the author should change...'}))
