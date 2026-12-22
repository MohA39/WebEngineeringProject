"""Manage users (Super Admin).  Run with:  python manage.py test accounts

Starter data: "admin" (Active, owns all 14 movies), "nour_admin" (Pending admin request),
four Active users, and the Super Admin.
"""
import io

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from movies.models import Movie
from reviews.models import Review

from .models import User

ACTIVE, PENDING, DEACTIVATED = User.Status.ACTIVE, User.Status.PENDING, User.Status.DEACTIVATED


class ManageUsersTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())

    def setUp(self):
        self.client.login(username='superadmin', password='Super1234')
        self.boss = User.objects.get(username='superadmin')

    def account(self, username):
        return User.objects.get(username=username)

    def post(self, name, username, **data):
        return self.client.post(reverse(name, args=[self.account(username).pk]), data)

    def message(self, response):
        return [str(m) for m in response.wsgi_request._messages][-1]


class AccessTests(ManageUsersTestCase):
    def test_only_the_super_admin(self):
        self.assertEqual(self.client.get(reverse('manage_users')).status_code, 200)
        for username, password in [('admin', 'Admin1234'), ('sara_m', 'User1234')]:
            self.client.login(username=username, password=password)
            self.assertEqual(self.client.get(reverse('manage_users')).status_code, 403)
            self.assertEqual(self.post('user_status', 'omar_k', status=DEACTIVATED).status_code, 403)
        self.assertEqual(self.account('omar_k').status, ACTIVE)

    def test_actions_need_post(self):
        self.assertEqual(self.client.get(reverse('user_status', args=[self.account('omar_k').pk])).status_code, 405)

    def test_own_account_and_super_admins_are_protected(self):
        response = self.post('user_status', 'superadmin', status=DEACTIVATED)
        self.assertEqual(self.message(response), 'That account is protected and cannot be changed here.')
        self.post('user_delete', 'superadmin')
        self.assertEqual(self.account('superadmin').status, ACTIVE)


class ListTests(ManageUsersTestCase):
    def test_pending_first_with_counts(self):
        response = self.client.get(reverse('manage_users'))
        rows = list(response.context['page'])
        self.assertEqual(rows[0].username, 'nour_admin')
        self.assertEqual((response.context['total'], response.context['pending']), (7, 1))
        self.assertEqual(next(r for r in rows if r.username == 'admin').movie_total, 14)
        page2 = self.client.get(reverse('manage_users'), {'page': 2})  # 6 per page; the Super Admin is 7th
        self.assertContains(page2, 'Your account &mdash; protected')

    def test_filters(self):
        def names(**params):
            return [u.username for u in self.client.get(reverse('manage_users'), params).context['page']]
        self.assertEqual(names(q='MALAK'), ['malak_a'])
        self.assertEqual(names(q='reviewbook.com'), ['admin', 'superadmin'])
        self.assertEqual(names(role='admin'), ['nour_admin', 'admin'])
        self.assertEqual(names(status='pending'), ['nour_admin'])
        self.assertIn('role', self.client.get(reverse('manage_users'), {'role': 'boss'}).context['filters'].errors)


class StatusTests(ManageUsersTestCase):
    def test_approve_a_request(self):
        response = self.post('user_status', 'nour_admin', status=ACTIVE, next='/users/?status=pending')
        self.assertRedirects(response, '/users/?status=pending')
        self.assertEqual(self.account('nour_admin').status, ACTIVE)
        self.assertTrue(self.client.login(username='nour_admin', password='Admin1234'))

    def test_deactivate_then_reactivate(self):
        self.post('user_status', 'omar_k', status=DEACTIVATED)
        self.assertEqual(self.account('omar_k').status, DEACTIVATED)
        self.post('user_status', 'omar_k', status=ACTIVE)
        self.assertEqual(self.account('omar_k').status, ACTIVE)

    def test_deactivated_user_is_logged_out(self):
        other = self.client_class()
        other.login(username='omar_k', password='User1234')
        self.post('user_status', 'omar_k', status=DEACTIVATED)
        self.assertFalse(other.get(reverse('home')).context['user'].is_authenticated)

    def test_steps_that_are_not_allowed(self):
        response = self.post('user_status', 'nour_admin', status=DEACTIVATED)  # Pending -> Deactivated
        self.assertEqual(self.message(response), 'That status change is not allowed.')
        self.post('user_status', 'omar_k', status='banana')
        self.assertEqual(self.account('omar_k').status, ACTIVE)


class RoleTests(ManageUsersTestCase):
    def test_promote_a_user(self):
        self.post('user_role', 'sara_m', role=User.Role.ADMIN)
        self.assertEqual(self.account('sara_m').role, User.Role.ADMIN)

    def test_demoting_an_admin_hands_over_their_movies(self):
        response = self.post('user_role', 'admin', role=User.Role.USER)
        self.assertEqual(self.message(response), 'admin is now User. 14 movies handed over to you.')
        self.assertEqual(Movie.objects.filter(created_by=self.boss).count(), 14)

    def test_rules(self):
        self.assertEqual(self.message(self.post('user_role', 'sara_m', role=User.Role.USER)), 'sara_m is already User.')
        self.post('user_role', 'sara_m', role=User.Role.SUPERADMIN)
        self.post('user_role', 'nour_admin', role=User.Role.USER)  # pending: not active
        self.assertEqual((self.account('sara_m').role, self.account('nour_admin').role), ('user', 'admin'))


class DeleteAndAddTests(ManageUsersTestCase):
    def test_delete_asks_first(self):
        url = reverse('user_delete', args=[self.account('malak_a').pk])
        self.assertContains(self.client.get(url), 'This deletes the account and 3 reviews')
        self.assertTrue(User.objects.filter(username='malak_a').exists())

    def test_delete_admin_hands_over_movies_and_removes_reviews(self):
        self.post('user_delete', 'admin')
        self.assertFalse(User.objects.filter(username='admin').exists())
        self.assertEqual(Movie.objects.count(), 14)
        self.assertEqual(Movie.objects.filter(created_by=self.boss).count(), 14)
        self.post('user_delete', 'malak_a')
        self.assertFalse(Review.objects.filter(user__username='malak_a').exists())

    def test_reject_a_request(self):
        self.assertContains(self.client.get(reverse('user_delete', args=[self.account('nour_admin').pk])), 'Reject request')
        response = self.post('user_delete', 'nour_admin')
        self.assertEqual(self.message(response), 'nour_admin’s admin request was rejected and removed.')

    def test_cancel_link_stays_on_this_site(self):
        url = reverse('user_delete', args=[self.account('omar_k').pk])
        self.assertEqual(self.client.get(url, {'next': 'https://evil.example/'}).context['next'], reverse('manage_users'))

    def test_add_admin_is_active_at_once(self):
        data = {'username': 'lina_admin', 'email': 'lina@example.com', 'password1': 'Strong1234', 'password2': 'Strong1234'}
        self.assertRedirects(self.client.post(reverse('user_add_admin'), data), reverse('manage_users'))
        lina = self.account('lina_admin')
        self.assertEqual((lina.role, lina.status), (User.Role.ADMIN, ACTIVE))

    def test_add_admin_validates(self):
        data = {'username': 'Admin', 'email': 'bad', 'password1': 'weak', 'password2': 'weak'}
        response = self.client.post(reverse('user_add_admin'), data)
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.context['add_open'])
        # password2 also gets Django's own checks ("too short", "too common")
        self.assertEqual(set(response.context['add_form'].errors), {'username', 'email', 'password1', 'password2'})
