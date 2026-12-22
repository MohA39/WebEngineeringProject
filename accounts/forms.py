from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.validators import RegexValidator
from django.db.models import Q

from .models import User

USERNAME_RULE = RegexValidator(r'^[A-Za-z0-9_]{3,20}$', 'Use 3-20 letters, digits or underscores.')
PASSWORD_HELP = 'At least 8 characters with an uppercase letter, a lowercase letter and a digit.'


class SignUpForm(UserCreationForm):
    # super admin is not in the list, so nobody can sign up as one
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
        self.fields['username'].widget.attrs['maxlength'] = 20
        self.fields['password1'].help_text = PASSWORD_HELP
        self.fields['password2'].label = 'Confirm password'
        self.fields['password2'].help_text = ''

    def clean_username(self):
        username = self.cleaned_data['username']
        # iexact so Sara_M and sara_m can't both sign up
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('That username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('That email is already registered.')
        return email

    def clean_password1(self):
        password = self.cleaned_data['password1']
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        if len(password) < 8 or not (has_upper and has_lower and has_digit):
            raise forms.ValidationError(PASSWORD_HELP)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        # new admins wait for the super admin to approve them
        if user.role == User.Role.ADMIN:
            user.status = User.Status.PENDING
        if commit:
            user.save()
        return user


class AddAdminForm(SignUpForm):
    """Used by the super admin, so there is no role field and no approval."""

    class Meta(SignUpForm.Meta):
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields['role']

    def save(self, commit=True):
        self.cleaned_data['role'] = User.Role.ADMIN
        user = super().save(commit=False)
        user.status = User.Status.ACTIVE
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    error_messages = {
        'invalid_login': 'Invalid username or password',
        'inactive': 'This account is inactive.',
    }

    def clean_username(self):
        # let people log in with any capitals (SARA_M = sara_m)
        username = self.cleaned_data['username']
        user = User.objects.filter(username__iexact=username).first()
        return user.username if user else username

    # Django calls this only after the password was correct
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.status == User.Status.PENDING:
            raise forms.ValidationError('Your admin account is waiting for Super Admin approval.')
        if user.status == User.Status.DEACTIVATED:
            raise forms.ValidationError('This account has been deactivated. Contact the Super Admin.')


class UserFilterForm(forms.Form):
    q = forms.CharField(required=False, max_length=100, label='Username or email',
                        widget=forms.TextInput(attrs={'placeholder': 'e.g. sara'}))
    role = forms.ChoiceField(required=False, choices=[('', 'All roles')] + User.Role.choices)
    status = forms.ChoiceField(required=False, choices=[('', 'All statuses')] + User.Status.choices)

    def filter(self, users):
        self.is_valid()
        data = self.cleaned_data  # only has the valid fields
        if data.get('q'):
            users = users.filter(Q(username__icontains=data['q']) | Q(email__icontains=data['q']))
        if data.get('role'):
            users = users.filter(role=data['role'])
        if data.get('status'):
            users = users.filter(status=data['status'])
        return users
