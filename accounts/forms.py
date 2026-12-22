"""Sign-up and login forms. All validation runs on the server, whatever the browser allows."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.validators import RegexValidator
from django.db import models

from .models import User

USERNAME_RULE = RegexValidator(r'^[A-Za-z0-9_]{3,20}$', 'Use 3-20 letters, digits or underscores.')
PASSWORD_RULE = RegexValidator(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9]).{8,}$',
                               'At least 8 characters with an uppercase letter, a lowercase letter and a digit.')


class SignUpForm(UserCreationForm):
    """New account. A user is Active at once; an admin waits for the Super Admin's approval."""

    # Only the two public roles; the Super Admin can't be chosen here.
    role = forms.ChoiceField(
        choices=[('', 'Choose a role...'), (User.Role.USER, 'User'), (User.Role.ADMIN, 'Administrator')],
        help_text='Administrator accounts must be approved by the Super Admin before first login.')
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ['username', 'email', 'role']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].validators.append(USERNAME_RULE)
        self.fields['username'].help_text = 'Letters, digits and underscores only (3 to 20 characters).'
        self.fields['username'].widget.attrs.update(
            {'minlength': 3, 'maxlength': 20, 'pattern': '[A-Za-z0-9_]+', 'autocomplete': 'username'})
        self.fields['password1'].validators.append(PASSWORD_RULE)
        self.fields['password1'].help_text = PASSWORD_RULE.message
        self.fields['password2'].label = 'Confirm password'
        self.fields['password2'].help_text = ''

    # Unique ignoring case: "Sara_M" and "sara_m" are the same account.
    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('That username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('That email is already registered.')
        return email

    def save(self, commit=True, created_by_super_admin=False):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        needs_approval = user.role == User.Role.ADMIN and not created_by_super_admin
        user.status = User.Status.PENDING if needs_approval else User.Status.ACTIVE
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Username + password. Wrong details always get one generic message; the account status
    (Pending / Deactivated) is only revealed after the password was right."""

    error_messages = {
        'invalid_login': 'Invalid username or password',
        'inactive': 'This account is inactive.',
    }

    def clean(self):
        # Usernames are case-insensitive, like in Phase 2: log in with the stored spelling.
        username = self.cleaned_data.get('username')
        if username:
            match = User.objects.filter(username__iexact=username.strip()).first()
            if match:
                self.cleaned_data['username'] = match.username
        return super().clean()

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.status == User.Status.PENDING:
            raise forms.ValidationError('Your admin account is waiting for Super Admin approval.', code='pending')
        if user.status == User.Status.DEACTIVATED:
            raise forms.ValidationError('This account has been deactivated. Contact the Super Admin.',
                                        code='deactivated')


class AddAdminForm(SignUpForm):
    """The Super Admin's 'Add an admin account' form: same rules as sign-up, the role is always
    admin, and the account is Active straight away (no approval needed)."""

    class Meta(SignUpForm.Meta):
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields['role']
        self.fields['username'].help_text = ''

    def save(self, commit=True):
        self.cleaned_data['role'] = User.Role.ADMIN
        return super().save(commit, created_by_super_admin=True)


class UserFilterForm(forms.Form):
    """Manage users filters. All optional; the ones filled in combine."""
    q = forms.CharField(required=False, max_length=100, label='Username or email',
                        widget=forms.TextInput(attrs={'placeholder': 'e.g. sara'}))
    role = forms.ChoiceField(required=False, choices=[('', 'All roles')] + User.Role.choices)
    status = forms.ChoiceField(required=False, choices=[('', 'All statuses')] + User.Status.choices)

    def filter(self, users):
        self.is_valid()  # an invalid value is shown as an error and skipped
        f = self.cleaned_data
        if f.get('q'):
            users = users.filter(models.Q(username__icontains=f['q']) | models.Q(email__icontains=f['q']))
        if f.get('role'):
            users = users.filter(role=f['role'])
        if f.get('status'):
            users = users.filter(status=f['status'])
        return users
