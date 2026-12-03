from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User, make_username_key


class RegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Şifre"
        self.fields["password2"].label = "Şifre (tekrar)"
        self.fields["password2"].help_text = ""

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username_key=make_username_key(username)).exists():
            raise forms.ValidationError("Bu kullanıcı adı zaten alınmış.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kayıtlı.")
        return email


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Kullanıcı adı veya e-posta")
    password = forms.CharField(label="Şifre", strip=False, widget=forms.PasswordInput)

    error_messages = {
        "invalid_login": "Kullanıcı adı/e-posta veya şifre hatalı.",
        "inactive": "Bu hesap devre dışı.",
    }
