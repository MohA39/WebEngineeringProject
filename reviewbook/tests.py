"""Home page, navbar and footer for each role.  Run with:  python manage.py test reviewbook"""
from django.core.management import call_command
from django.test import TestCase

from accounts.models import User


class HomePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=open('/dev/null', 'w'))  # the same demo data as the site

    def page(self, username=None, password=None):
        if username:
            self.client.login(username=username, password=password)
        return self.client.get('/')

    def test_visitor(self):
        response = self.page()
        html = response.content.decode()
        self.assertContains(response, 'Log in to browse')
        self.assertContains(response, 'join us!')
        self.assertContains(response, 'Pick your type')
        self.assertNotIn('dashboard', html)
        self.assertEqual([c['title'] for c in response.context['footer_columns']], ['Explore', 'Account'])

    def test_user(self):
        response = self.page('sara_m', 'User1234')
        self.assertContains(response, 'Pick your type')
        self.assertNotContains(response, 'join us!')
        self.assertNotContains(response, 'dashboard')

    def test_genre_counts(self):
        genres = {g['name']: g['count'] for g in self.page().context['genres']}
        self.assertEqual(genres, {'Comedy': 2, 'Drama': 2, 'Romance': 3, 'Family': 2,
                                  'Thriller': 2, 'Documentary': 1, 'Science Fiction': 2})

    def test_featured_uses_approved_ratings_only(self):
        featured = list(self.page().context['featured'])
        # Approved reviews: Breakfast Club 5, 10 Things 5, Princess Diaries 4, Tune in for Love 4.
        # The pending 1-star and rejected 2-star reviews of Princess Diaries must not count.
        # A tie goes to the lower id (as in Phase 2), so Princess Diaries (3) beats Tune in for Love (4).
        self.assertEqual([m.title for m in featured],
                         ['The Breakfast Club', '10 Things I Hate About You', 'The Princess Diaries'])
        self.assertEqual([m.avg_rating for m in featured], [5, 5, 4])

    def test_admin_dashboard(self):
        response = self.page('admin', 'Admin1234')
        stats = dict(response.context['stats'])
        self.assertEqual(stats, {'Movies': 14, 'Pending reviews': 3, 'Approved reviews': 4, 'Rejected reviews': 1})
        self.assertContains(response, 'Admin dashboard')
        self.assertNotContains(response, 'Pick your type')
        self.assertNotIn('Pending admin requests', stats)  # Super Admin only

    def test_super_admin_dashboard(self):
        response = self.page('superadmin', 'Super1234')
        stats = dict(response.context['stats'])
        self.assertEqual(stats['Members'], 6)
        self.assertEqual(stats['Pending admin requests'], 1)
        self.assertContains(response, 'Super Admin')  # navbar badge

    def test_navbar_badge_only_for_admins(self):
        self.assertNotContains(self.page('sara_m', 'User1234'), 'navbar__badge')
        self.client.logout()
        self.assertContains(self.page('admin', 'Admin1234'), '<small class="navbar__badge">')
