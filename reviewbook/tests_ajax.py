"""The two Ajax features (see README.md).  Run with:  python manage.py test reviewbook"""
import io

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from reviews.models import Review

AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


class AjaxTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())


class UsernameCheckTests(AjaxTestCase):
    def check(self, username, **extra):
        return self.client.get(reverse('check_username'), {'username': username}, **{**AJAX, **extra})

    def test_answers(self):
        free = self.check('lina_22').json()
        self.assertEqual((free['available'], free['message']), (True, '“lina_22” is available.'))
        self.assertEqual(self.check('SARA_M').json()['message'], 'That username is already taken.')
        self.assertEqual(self.check('a!').json()['message'], 'Use 3-20 letters, digits or underscores.')
        self.assertFalse(self.check('').json()['available'])

    def test_who_may_ask(self):
        self.client.login(username='superadmin', password='Super1234')
        self.assertEqual(self.check('lina_22').status_code, 200)
        for username, password in [('sara_m', 'User1234'), ('admin', 'Admin1234')]:
            self.client.login(username=username, password=password)
            response = self.check('lina_22')
            self.assertEqual(response.status_code, 403)
            self.assertFalse(response.json()['ok'])

    def test_only_for_scripts_and_get(self):
        self.assertEqual(self.client.get(reverse('check_username'), {'username': 'x'}).status_code, 400)
        self.assertEqual(self.client.post(reverse('check_username'), **AJAX).status_code, 405)

    def test_pages_load_the_script(self):
        self.assertContains(self.client.get(reverse('signup')), 'js/username-check.js')
        self.client.login(username='superadmin', password='Super1234')
        self.assertContains(self.client.get(reverse('manage_users')), 'data-username-check=')


class QueueAjaxTests(AjaxTestCase):
    def setUp(self):
        self.client.login(username='admin', password='Admin1234')
        self.review = Review.objects.get(user__username='user123')  # Pending

    def approve(self, **extra):
        return self.client.post(reverse('review_approve', args=[self.review.pk]), **{**AJAX, **extra})

    def reject(self, message):
        return self.client.post(reverse('review_reject', args=[self.review.pk]), {'message': message}, **AJAX)

    def test_approve(self):
        data = self.approve().json()
        self.assertEqual((data['ok'], data['review']['status'], data['pending']), (True, 'Approved', 2))
        self.assertEqual(data['message'], f'Review #{self.review.pk} approved.')

    def test_reject_and_its_validation(self):
        response = self.reject('   ')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['errors']['message'], ['A rejection message is required.'])
        data = self.reject('Please explain your rating.').json()
        self.assertEqual((data['review']['status'], data['review']['rejection_message']),
                         ('Rejected', 'Please explain your rating.'))

    def test_already_decided(self):
        self.approve()
        response = self.approve()
        self.assertEqual(response.status_code, 409)
        self.assertIn('no longer Pending', response.json()['message'])

    def test_permissions(self):
        self.client.login(username='sara_m', password='User1234')
        self.assertEqual(self.approve().status_code, 403)
        self.client.logout()
        response = self.approve()
        self.assertEqual((response.status_code, response.json()['ok']), (401, False))
        self.review.refresh_from_db()
        self.assertEqual(self.review.status, 'Pending')

    def test_deactivated_meanwhile(self):
        User.objects.filter(username='admin').update(status=User.Status.DEACTIVATED)
        self.assertEqual(self.approve().status_code, 401)

    def test_csrf_is_required(self):
        from django.test import Client
        strict = Client(enforce_csrf_checks=True)
        strict.login(username='admin', password='Admin1234')
        response = strict.post(reverse('review_approve', args=[self.review.pk]), **AJAX)
        self.assertEqual(response.status_code, 403)
        self.review.refresh_from_db()
        self.assertEqual(self.review.status, 'Pending')

    def test_without_javascript_it_still_works(self):
        response = self.client.post(reverse('review_approve', args=[self.review.pk]))
        self.assertRedirects(response, reverse('review_queue'))
