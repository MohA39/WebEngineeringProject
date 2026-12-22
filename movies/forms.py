from django import forms
from django.core.validators import FileExtensionValidator
from django.utils import timezone

from .models import GENRES, Movie

POSTER_MAX_SIZE = 3 * 1024 * 1024  # 3 MB


def next_year():
    return timezone.localdate().year + 1


class MovieForm(forms.ModelForm):
    remove_poster = forms.BooleanField(required=False, label='Remove the current poster')

    class Meta:
        model = Movie
        fields = ['title', 'genre', 'release_year', 'director', 'description', 'poster']
        labels = {'poster': 'Movie poster'}
        help_texts = {
            'release_year': 'From 1888 up to next year.',
            'description': 'Between 20 and 1000 characters.',
            'poster': 'Optional. JPG, PNG or WebP, up to 3 MB.',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Mean Girls'}),
            'director': forms.TextInput(attrs={'placeholder': 'e.g. Mark Waters'}),
            'description': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Write a short summary of the movie...'}),
            'release_year': forms.NumberInput(attrs={'placeholder': 'e.g. 2004'}),
            'poster': forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['genre'].choices = [('', 'Choose a genre...')] + [(g, g) for g in GENRES]
        self.fields['release_year'].widget.attrs.update(min=1888, max=next_year())
        self.fields['poster'].validators.append(FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']))
        if not self.instance.poster:
            del self.fields['remove_poster']

    def clean_release_year(self):
        year = self.cleaned_data['release_year']
        if year > next_year():
            raise forms.ValidationError(f'The release year can be at most {next_year()}.')
        return year

    def clean_poster(self):
        poster = self.cleaned_data['poster']
        if 'poster' in self.files:
            if poster.size > POSTER_MAX_SIZE:
                raise forms.ValidationError('The poster must be smaller than 3 MB.')
            # checks the real type, in case someone renamed another file to .png
            if poster.image.format not in ['JPEG', 'PNG', 'WEBP']:
                raise forms.ValidationError('The poster must be a JPG, PNG or WebP image.')
        return poster

    def clean(self):
        data = super().clean()
        same_movie = Movie.objects.filter(title__iexact=data.get('title'), release_year=data.get('release_year'))
        if same_movie.exclude(pk=self.instance.pk).exists():
            self.add_error('title', 'A movie with this title and release year already exists.')
        return data

    def save(self, commit=True):
        movie = super().save(commit=False)
        old_poster = self.initial.get('poster')
        if self.cleaned_data.get('remove_poster') and 'poster' not in self.files:
            movie.poster = ''
        if commit:
            movie.save()
            # delete the old file if the poster was changed or removed
            if old_poster and old_poster.name != movie.poster.name:
                old_poster.storage.delete(old_poster.name)
        return movie


class MovieSearchForm(forms.Form):
    title = forms.CharField(required=False, max_length=100, label='Movie title',
                            widget=forms.TextInput(attrs={'placeholder': 'e.g. The Breakfast Club'}))
    id = forms.IntegerField(required=False, min_value=1, label='Movie ID',
                            widget=forms.NumberInput(attrs={'placeholder': 'e.g. 1'}))
    genre = forms.ChoiceField(required=False, choices=[('', 'All genres')] + [(g, g) for g in GENRES])
    release_year = forms.IntegerField(required=False, min_value=1888, label='Release year',
                                      widget=forms.NumberInput(attrs={'placeholder': 'e.g. 1999'}))
    director = forms.CharField(required=False, max_length=80,
                               widget=forms.TextInput(attrs={'placeholder': 'e.g. John Hughes'}))

    def filter(self, movies):
        self.is_valid()
        data = self.cleaned_data  # only has the valid fields
        if data.get('id'):
            movies = movies.filter(pk=data['id'])
        if data.get('title'):
            movies = movies.filter(title__icontains=data['title'])
        if data.get('genre'):
            movies = movies.filter(genre=data['genre'])
        if data.get('release_year'):
            movies = movies.filter(release_year=data['release_year'])
        if data.get('director'):
            movies = movies.filter(director__icontains=data['director'])
        return movies
