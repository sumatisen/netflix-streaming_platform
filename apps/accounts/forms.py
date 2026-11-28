from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class RegistrationForm(forms.Form):
    full_name = forms.CharField(max_length=120, strip=True)
    username = forms.CharField(max_length=32, strip=True)
    email = forms.EmailField()
    plan_slug = forms.CharField(required=False, max_length=32)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean_username(self):
        uname = self.cleaned_data["username"]
        if " " in uname:
            raise forms.ValidationError("Username cannot contain spaces.")
        if User.objects.filter(username__iexact=uname).exists():
            raise forms.ValidationError("That username is already taken.")
        return uname

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get("password")
        cpwd = cleaned.get("confirm_password")
        if pwd and cpwd and pwd != cpwd:
            self.add_error("confirm_password", "Passwords do not match.")
        if pwd:
            validate_password(pwd)
        return cleaned


class LoginForm(forms.Form):
    identifier = forms.CharField(max_length=150, strip=True)
    password = forms.CharField(widget=forms.PasswordInput)
    remember_me = forms.BooleanField(required=False, initial=True)


class AccountSettingsForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "marketing_opt_in")
