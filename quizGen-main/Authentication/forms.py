from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(required=False)
    last_name = forms.CharField(required=False)

    class Meta:
        model = CustomUser
        fields = ["first_name", "last_name", "email", "password1"]  # removed password2

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove password2 field if inherited from UserCreationForm
        if "password2" in self.fields:
            self.fields.pop("password2")


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email")  # AuthenticationForm expects 'username'
    password = forms.CharField(widget=forms.PasswordInput)
