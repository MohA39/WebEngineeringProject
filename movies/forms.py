"""
Movie forms. Every rule is checked here on the server (the browser's own checks are switched off
with `novalidate`), so a request sent around the page still can't save a bad movie.
"""
from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.core.validators import FileExtensionValidator
from django.utils import timezone

from .models import GENRES, Movie

POSTER_FORMATS = {'JPEG', 'PNG', 'WEBP'}
POSTER_MAX_BYTES = 3 * 1024 * 1024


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
            # A plain file box; removing the old poster is the separate checkbox above.
            'poster': forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['genre'].choices = [('', 'Choose a genre...')] + [(g, g) for g in GENRES]
        self.fields['release_year'].widget.attrs.update(min=1888, max=next_year())
        self.fields['poster'].validators.append(FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']))
        if not self.instance.poster:
            del self.fields['remove_poster']  # nothing to remove when adding, or when there is no poster

    def clean_release_year(self):
        year = self.cleaned_data['release_year']
        if year > next_year():
            raise forms.ValidationError(f'The release year can be at most {next_year()}.')
        return year

    def clean_poster(self):
        poster = self.cleaned_data.get('poster')
        if isinstance(poster, UploadedFile):  # a new upload (not the poster already saved)
            if poster.size > POSTER_MAX_BYTES:
                raise forms.ValidationError('The poster must be smaller than 3 MB.')
            # Django has already opened it with Pillow; check what the file really is, not its name.
            if getattr(poster, 'image', None) and poster.image.format not in POSTER_FORMATS:
                raise forms.ValidationError('The poster must be a JPG, PNG or WebP image.')
        return poster

    def clean(self):
        data = super().clean()
        title, year = data.get('title'), data.get('release_year')
        if title and year:
            duplicate = (Movie.objects.filter(title__iexact=title, release_year=year)
                         .exclude(pk=self.instance.pk).exists())
            if duplicate:
                self.add_error('title', 'A movie with this title and release year already exists.')
        return data

    def save(self, commit=True):
        movie = super().save(commit=False)
        new_upload = 'poster' in self.changed_data
        old = Movie.objects.filter(pk=movie.pk).values_list('poster', flat=True).first() if movie.pk else ''
        if self.cleaned_data.get('remove_poster') and not new_upload:
            movie.poster = ''
        if commit:
            movie.save()
            # Delete the old file when it was replaced or removed, so media/ doesn't fill up.
            if old and old != movie.poster.name:
                movie.poster.storage.delete(old)
        return movie


class MovieSearchForm(forms.Form):
    """The search filters. All optional; the ones filled in combine."""
    title = forms.CharField(required=False, max_length=100, label='Movie title',
                            widget=forms.TextInput(attrs={'placeholder': 'e.g. The Breakfast Club'}))
    id = forms.IntegerField(required=False, min_value=1, label='Movie ID',
                            widget=forms.NumberInput(attrs={'placeholder': 'e.g. 1'}))
    genre = forms.ChoiceField(required=False, choices=[('', 'All genres')] + [(g, g) for g in GENRES])
    release_year = forms.IntegerField(required=False, min_value=1888, label='Release year',
                                      widget=forms.NumberInput(attrs={'placeholder': 'e.g. 1999'}))
    director = forms.CharField(required=False, max_length=80,
                               widget=forms.TextInput(attrs={'placeholder': 'e.g. John Hughes'}))

    def __init__(self, data=None, **kwargs):
        if data is not None:  # accept the genre in any letter case, e.g. ?genre=romance
            data = data.copy()
            wanted = data.get('genre', '').strip().lower()
            data['genre'] = next((g for g in GENRES if g.lower() == wanted), data.get('genre', ''))
        super().__init__(data, **kwargs)

    def filter(self, movies):
        """Applies the valid filters (an invalid one is shown as an error and skipped)."""
        self.is_valid()
        f = self.cleaned_data
        if f.get('id'):
            movies = movies.filter(pk=f['id'])
        if f.get('title'):
            movies = movies.filter(title__icontains=f['title'])
        if f.get('genre'):
            movies = movies.filter(genre=f['genre'])
        if f.get('release_year'):
            movies = movies.filter(release_year=f['release_year'])
        if f.get('director'):
            movies = movies.filter(director__icontains=f['director'])
        return movies

    @property
    def is_filtered(self):
        return any(self.cleaned_data.get(name) for name in self.fields)
