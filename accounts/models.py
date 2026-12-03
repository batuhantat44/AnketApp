from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

username_validator = RegexValidator(
    regex=r"^[A-Za-z0-9_çÇğĞıİöÖşŞüÜ]{3,20}$",
    message="Kullanıcı adı 3-20 karakter olmalı; yalnızca harf, rakam ve alt çizgi içerebilir.",
)


def make_username_key(username):
    """Büyük/küçük harf ve İ/ı/I/i farkını yok sayan benzersizlik anahtarı."""
    for char in ("İ", "I", "ı"):
        username = username.replace(char, "i")
    return username.lower()


class User(AbstractUser):
    username = models.CharField(
        "kullanıcı adı",
        max_length=20,
        unique=True,
        validators=[username_validator],
        error_messages={"unique": "Bu kullanıcı adı zaten alınmış."},
    )
    email = models.EmailField(
        "e-posta",
        unique=True,
        error_messages={"unique": "Bu e-posta adresi zaten kayıtlı."},
    )
    username_key = models.CharField(max_length=20, unique=True, editable=False)

    REQUIRED_FIELDS = ["email"]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.username_key = make_username_key(self.username)
        super().save(*args, **kwargs)
