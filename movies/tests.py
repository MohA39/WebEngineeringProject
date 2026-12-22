"""Movie pages: browse, search, details, add, edit, delete.  Run with:  python manage.py test movies"""
import io
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import User
from reviews.models import Review

from .forms import next_year
from .models import Movie

MEDIA = tempfile.mkdtemp()  # uploads made by the tests go here, not into the real media/ folder


def png(name='poster.png', size=(20, 30)):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'red').save(buffer, 'PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


GOOD = {'title': 'Mean Girls', 'genre': 'Comedy', 'release_year': 2004, 'director': 'Mark Waters',
        'description': 'A new girl learns the rules of high school the hard way.'}


@override_settings(MEDIA_ROOT=MEDIA)
class MovieTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())  # 14 movies, all added by "admin"
        User.objects.create_user('mona', 'mona@example.com', 'Admin1234', role=User.Role.ADMIN)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def login(self, username):
        password = {'admin': 'Admin1234', 'mona': 'Admin1234', 'superadmin': 'Super1234'}.get(username, 'User1234')
        self.assertTrue(self.client.login(username=username, password=password))

    def movie(self, title):
        return Movie.objects.get(title=title)


class AccessTests(MovieTestCase):
    def test_visitor_is_sent_to_login(self):
        for name in ['movie_list', 'movie_search', 'manage_movies', 'movie_add']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_user_pages(self):
        self.login('sara_m')
        codes = [self.client.get(reverse(n)).status_code for n in ['movie_list', 'movie_search', 'manage_movies', 'movie_add']]
        self.assertEqual(codes, [200, 200, 403, 403])

    def test_admin_pages(self):
        self.login('admin')
        codes = [self.client.get(reverse(n)).status_code for n in ['movie_list', 'manage_movies', 'movie_add']]
        self.assertEqual(codes, [403, 200, 200])

    def test_details_for_users_and_admins(self):
        pk = self.movie('The Breakfast Club').pk
        for username in ['sara_m', 'admin', 'superadmin']:
            self.login(username)
            self.assertEqual(self.client.get(reverse('movie_detail', args=[pk])).status_code, 200)

    def test_missing_movie(self):
        self.login('sara_m')
        response = self.client.get(reverse('movie_detail', args=[999]))
        self.assertContains(response, 'Movie not found', status_code=404)


class SearchTests(MovieTestCase):
    def titles(self, **params):
        self.login('sara_m')
        return [m.title for m in self.client.get(reverse('movie_list'), params).context['page']]

    def test_all_movies_six_per_page(self):
        self.login('sara_m')
        page = self.client.get(reverse('movie_list')).context['page']
        self.assertEqual((page.paginator.count, page.paginator.num_pages, len(page)), (14, 3, 6))
        self.assertEqual(len(self.client.get(reverse('movie_list'), {'page': 3}).context['page']), 2)
        self.assertEqual(self.client.get(reverse('movie_list'), {'page': 'abc'}).context['page'].number, 1)

    def test_filters(self):
        self.assertEqual(self.titles(title='BREAKFAST'), ['The Breakfast Club'])
        self.assertEqual(len(self.titles(genre='romance')), 3)  # any letter case
        self.assertEqual(self.titles(director='hughes', release_year=1985), ['The Breakfast Club'])
        self.assertEqual(self.titles(id=self.movie('The Princess Diaries').pk), ['The Princess Diaries'])
        self.assertEqual(self.titles(title='zzz'), [])

    def test_bad_filter_is_reported(self):
        self.login('sara_m')
        form = self.client.get(reverse('movie_list'), {'release_year': 1500}).context['form']
        self.assertIn('release_year', form.errors)

    def test_page_links_keep_the_filters(self):
        self.login('sara_m')
        response = self.client.get(reverse('movie_list'), {'director': 'a'})
        self.assertGreater(response.context['page'].paginator.num_pages, 1)
        self.assertContains(response, 'href="?director=a&page=2"')
        chip = next(c for c in response.context['chips'] if c['label'] == 'Drama')
        self.assertEqual(chip['query'], 'director=a&genre=Drama')


class DetailTests(MovieTestCase):
    def test_only_approved_reviews_count(self):
        self.login('sara_m')
        movie = self.movie('The Princess Diaries')  # one approved 4, one pending 1, one rejected 2
        response = self.client.get(reverse('movie_detail', args=[movie.pk]))
        self.assertContains(response, '4 / 5 (1 review)')
        self.assertEqual([r.status for r in response.context['reviews']], ['Approved'])
        self.assertNotContains(response, 'Boring. Nothing happens.')

    def test_edit_button_only_for_owner_or_super_admin(self):
        url = reverse('movie_detail', args=[self.movie('The Breakfast Club').pk])
        for username, shown in [('admin', True), ('superadmin', True), ('mona', False), ('sara_m', False)]:
            self.login(username)
            self.assertEqual(self.client.get(url).context['can_manage'], shown, username)


class AddMovieTests(MovieTestCase):
    def add(self, **changes):
        self.login('mona')
        return self.client.post(reverse('movie_add'), {**GOOD, **changes})

    def errors(self, **changes):
        return self.add(**changes).context['form'].errors

    def test_add(self):
        response = self.add(poster=png())
        self.assertRedirects(response, reverse('manage_movies'))
        movie = self.movie('Mean Girls')
        self.assertEqual(movie.created_by.username, 'mona')
        self.assertTrue(movie.poster.name.startswith('posters/'))

    def test_created_by_cannot_be_forged(self):
        self.add(created_by=User.objects.get(username='superadmin').pk)
        self.assertEqual(self.movie('Mean Girls').created_by.username, 'mona')

    def test_required_fields(self):
        self.login('mona')
        errors = self.client.post(reverse('movie_add'), {'title': '   '}).context['form'].errors
        self.assertEqual(set(errors), {'title', 'genre', 'release_year', 'director', 'description'})

    def test_field_rules(self):
        self.assertIn('release_year', self.errors(release_year=1700))
        self.assertIn(f'The release year can be at most {next_year()}.', self.errors(release_year=next_year() + 1)['release_year'])
        self.assertIn('Letters, spaces, dots and hyphens only.', self.errors(director='Mark W4ters!')['director'])
        self.assertIn('description', self.errors(description='Too short'))
        self.assertIn('genre', self.errors(genre='Horror'))
        self.assertIn('title', self.errors(title='x' * 101))

    def test_duplicate_title_and_year_ignoring_case(self):
        errors = self.errors(title='the breakfast club', release_year=1985)
        self.assertEqual(errors['title'], ['A movie with this title and release year already exists.'])
        self.assertEqual(self.add(title='The Breakfast Club', release_year=2030 if next_year() >= 2030 else next_year()).status_code, 302)

    def test_poster_rules(self):
        fake = SimpleUploadedFile('poster.png', b'not really an image', content_type='image/png')
        self.assertIn('poster', self.errors(poster=fake))
        gif = io.BytesIO()
        Image.new('RGB', (5, 5)).save(gif, 'GIF')
        self.assertIn('poster', self.errors(poster=SimpleUploadedFile('poster.gif', gif.getvalue())))
        big = io.BytesIO()
        Image.effect_noise((1300, 1300), 100).convert('RGB').save(big, 'PNG')
        self.assertGreater(len(big.getvalue()), 3 * 1024 * 1024)
        self.assertIn('The poster must be smaller than 3 MB.', self.errors(poster=SimpleUploadedFile('big.png', big.getvalue()))['poster'])


class EditDeleteTests(MovieTestCase):
    def test_owner_and_super_admin_can_edit(self):
        movie = self.movie('The Breakfast Club')
        for username in ['admin', 'superadmin']:
            self.login(username)
            data = {**GOOD, 'title': movie.title, 'release_year': movie.release_year, 'description': f'Edited by {username}, ' + 'x' * 20}
            self.assertRedirects(self.client.post(reverse('movie_edit', args=[movie.pk]), data), reverse('manage_movies'))
        movie.refresh_from_db()
        self.assertTrue(movie.description.startswith('Edited by superadmin'))
        self.assertEqual(movie.created_by.username, 'admin')  # editing doesn't change the owner

    def test_other_admin_cannot_edit_or_delete(self):
        movie = self.movie('The Breakfast Club')
        self.login('mona')
        self.assertEqual(self.client.get(reverse('movie_edit', args=[movie.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('movie_edit', args=[movie.pk]), GOOD).status_code, 403)
        self.assertEqual(self.client.post(reverse('movie_delete', args=[movie.pk])).status_code, 403)
        self.assertTrue(Movie.objects.filter(pk=movie.pk).exists())

    def test_remove_and_replace_poster(self):
        movie = self.movie('The Breakfast Club')
        self.assertTrue(movie.poster)
        self.login('admin')
        base = {**GOOD, 'title': movie.title, 'release_year': movie.release_year}
        self.client.post(reverse('movie_edit', args=[movie.pk]), {**base, 'remove_poster': 'on'})
        movie.refresh_from_db()
        self.assertFalse(movie.poster)
        self.client.post(reverse('movie_edit', args=[movie.pk]), {**base, 'poster': png('new.png')})
        movie.refresh_from_db()
        self.assertIn('new', movie.poster.name)

    def test_failed_edit_still_previews_the_saved_poster(self):
        movie = self.movie('The Breakfast Club')
        self.login('admin')
        data = {**GOOD, 'title': 'Changed', 'description': 'short', 'poster': png('new.png')}
        response = self.client.post(reverse('movie_edit', args=[movie.pk]), data)
        self.assertIn('description', response.context['form'].errors)
        self.assertContains(response, movie.poster.url)
        self.assertEqual(response.context['editing'].title, 'The Breakfast Club')

    def test_delete_asks_first_then_removes_reviews(self):
        movie = self.movie('The Princess Diaries')
        self.login('admin')
        response = self.client.get(reverse('movie_delete', args=[movie.pk]))
        self.assertContains(response, '3 reviews')
        self.assertTrue(Movie.objects.filter(pk=movie.pk).exists())  # GET only asks
        response = self.client.post(reverse('movie_delete', args=[movie.pk]))
        self.assertRedirects(response, reverse('manage_movies'))
        self.assertFalse(Movie.objects.filter(pk=movie.pk).exists())
        self.assertFalse(Review.objects.filter(movie_id=movie.pk).exists())

    def test_manage_page_shows_view_only_for_other_admins(self):
        self.login('mona')
        response = self.client.get(reverse('manage_movies'))
        self.assertContains(response, 'View only', count=6)
        self.assertNotContains(response, '>Edit<')
