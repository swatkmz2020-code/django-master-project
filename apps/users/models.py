from django.db import models
from django.contrib.auth.models import AbstractUser


class CustomUser(AbstractUser):
    email = models.EmailField(
        "Электронная почта",
        null=True, 
        blank=True, 
        unique=True
    )

    avatar = models.ImageField(
        upload_to="user_avatars/",
        blank=True,
        null=True
    )

    class Meta:
        verbose_name = 'пользователь'
        verbose_name_plural = "пользователи"
    # db_table = '...'


    def __str__(self):
        return self.username



