from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .models import make_username_key


class UsernameOrEmailBackend(ModelBackend):
    """Kullanıcı adı veya e-posta ile giriş."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or password is None:
            return None
        User = get_user_model()
        username = username.strip()
        if "@" in username:
            lookup = {"email": username.lower()}
        else:
            lookup = {"username_key": make_username_key(username)}
        try:
            user = User.objects.get(**lookup)
        except User.DoesNotExist:
            User().set_password(password)  # zamanlama farkını azaltır
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
