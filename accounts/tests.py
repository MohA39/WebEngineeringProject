from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import path, reverse

from .decorators import role_required
from .models import User


# simple pages to test role_required
@role_required(User.Role.USER)
def user_page(request):
    return HttpResponse('user page')


@role_required(User.Role.ADMIN)
def admin_page(request):
    return HttpResponse('admin page')


@role_required(User.Role.SUPERADMIN)
def super_page(request):
    return HttpResponse('super page')


urlpatterns = [
    path('t/user/', user_page), path('t/admin/', admin_page), path('t/super/', super_page),
] + __import__('reviewbook.urls', fromlist=['urlpatterns']).urlpatterns

GOOD = {'username': 'new_user', 'email': 'new@example.com', 'password1': 'Strong1234x',
        'password2': 'Strong1234x', 'role': 'user'}


def make(username, role=User.Role.USER, status=User.Status.ACTIVE, password='Strong1234x'):
    return User.objects.create_user(username=username, email=f'{username}@example.com',
                                    password=password, role=role, status=status)


class SignUpTests(TestCase):
    def post(self, **changes):
        return self.client.post(reverse('signup'), {**GOOD, **changes})

    def test_user_signup_is_active_and_password_hashed(self):
        response = self.post()
        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='new_user')
        self.assertEqual((user.role, user.status), (User.Role.USER, User.Status.ACTIVE))
        self.assertNotEqual(user.password, 'Strong1234x')
        self.assertTrue(user.check_password('Strong1234x'))

    def test_admin_signup_is_pending(self):
        self.post(username='new_admin', email='a@example.com', role='admin')
        self.assertEqual(User.objects.get(username='new_admin').status, User.Status.PENDING)

    def test_cannot_sign_up_as_super_admin(self):
        response = self.post(role=User.Role.SUPERADMIN)
        self.assertFormError(response.context['form'], 'role',
                             f'Select a valid choice. {User.Role.SUPERADMIN} is not one of the available choices.')

    def test_required_fields(self):
        response = self.client.post(reverse('signup'), {})
        form = response.context['form']
        for field in ['username', 'email', 'password1', 'password2', 'role']:
            self.assertIn('This field is required.', form.errors[field])

    def test_field_rules(self):
        make('sara_m')
        form = self.post(username='SARA_M', email='not-an-email', password2='Different1234').context['form']
        self.assertIn('That username is already taken.', form.errors['username'])
        self.assertIn('Enter a valid email address.', form.errors['email'])
        self.assertTrue(form.errors['password2'])
        form = self.post(username='a!', password1='alllowercase1', password2='alllowercase1').context['form']
        self.assertIn('Use 3-20 letters, digits or underscores.', form.errors['username'])
        self.assertTrue(any('uppercase' in e for e in form.errors['password1']))

    def test_email_unique_ignoring_case(self):
        make('first')
        form = self.post(email='FIRST@example.com').context['form']
        self.assertIn('That email is already registered.', form.errors['email'])


class LoginTests(TestCase):
    def login(self, username, password='Strong1234x'):
        return self.client.post(reverse('login'), {'username': username, 'password': password})

    def error(self, response):
        return response.context['form'].non_field_errors()[0]

    def test_login_and_logout(self):
        make('sara_m')
        self.assertRedirects(self.login('sara_m'), reverse('home'))
        self.assertEqual(self.client.get(reverse('home')).context['user'].username, 'sara_m')
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
        self.assertFalse(self.client.get(reverse('home')).context['user'].is_authenticated)

    def test_next_only_inside_our_site(self):
        make('sara_m')
        data = {'username': 'sara_m', 'password': 'Strong1234x'}
        self.assertRedirects(self.client.post(reverse('login') + '?next=/movies/', data), '/movies/')
        self.client.logout()
        self.assertRedirects(self.client.post(reverse('login') + '?next=https://evil.example/', data), reverse('home'))

    def test_username_is_case_insensitive(self):
        make('sara_m')
        self.assertRedirects(self.login('SARA_M'), reverse('home'))

    def test_wrong_details_get_one_generic_message(self):
        make('sara_m')
        self.assertEqual(self.error(self.login('sara_m', 'wrong')), 'Invalid username or password')
        self.assertEqual(self.error(self.login('nobody')), 'Invalid username or password')

    def test_pending_and_deactivated_are_blocked(self):
        make('nour', role=User.Role.ADMIN, status=User.Status.PENDING)
        make('gone', status=User.Status.DEACTIVATED)
        self.assertIn('waiting for Super Admin approval', self.error(self.login('nour')))
        self.assertIn('deactivated', self.error(self.login('gone')))
        self.assertEqual(self.error(self.login('nour', 'wrong')), 'Invalid username or password')

    def test_deactivated_while_logged_in_is_logged_out(self):
        user = make('sara_m')
        self.login('sara_m')
        User.objects.filter(pk=user.pk).update(status=User.Status.DEACTIVATED)
        self.assertFalse(self.client.get(reverse('home')).context['user'].is_authenticated)

    def test_logged_in_users_are_sent_away_from_login_and_signup(self):
        make('sara_m')
        self.login('sara_m')
        self.assertRedirects(self.client.get(reverse('login')), reverse('home'))
        self.assertRedirects(self.client.get(reverse('signup')), reverse('home'))


@override_settings(ROOT_URLCONF=__name__)
class RoleGuardTests(TestCase):
    def as_role(self, role):
        make(role, role=role)
        self.client.login(username=role, password='Strong1234x')

    def codes(self):
        return [self.client.get(url).status_code for url in ('/t/user/', '/t/admin/', '/t/super/')]

    def test_visitor_is_sent_to_login(self):
        response = self.client.get('/t/admin/')
        self.assertRedirects(response, reverse('login') + '?next=/t/admin/', fetch_redirect_response=False)

    def test_user(self):
        self.as_role(User.Role.USER)
        self.assertEqual(self.codes(), [200, 403, 403])

    def test_admin(self):
        self.as_role(User.Role.ADMIN)
        self.assertEqual(self.codes(), [403, 200, 403])

    def test_super_admin_counts_as_admin(self):
        self.as_role(User.Role.SUPERADMIN)
        self.assertEqual(self.codes(), [403, 200, 200])
