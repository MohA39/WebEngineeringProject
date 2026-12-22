from django import forms
from django.utils import timezone

from movies.models import Movie

from .models import Review


class ReviewForm(forms.ModelForm):
    movie = forms.ModelChoiceField(queryset=Movie.objects.all(), empty_label='Choose a movie...')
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

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        # the movie can't be changed when editing
        if self.instance.pk:
            del self.fields['movie']

    def clean_movie(self):
        movie = self.cleaned_data['movie']
        if Review.objects.filter(user=self.user, movie=movie).exists():
            raise forms.ValidationError('You already have a review for this movie. Edit it from My reviews.')
        return movie

    def save(self, commit=True):
        review = super().save(commit=False)
        review.user = self.user
        # an admin has to check it again after every change
        review.status = Review.Status.PENDING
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
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Explain what the author should change...'}))
