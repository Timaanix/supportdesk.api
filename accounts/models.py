from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        USER = "user", "Пользователь"
        MANAGER = "manager", "Менеджер поддержки"

    email = models.EmailField("email", unique=True)
    role = models.CharField("роль", max_length=20, choices=Role.choices, default=Role.USER)

    @property
    def is_manager(self):
        # суперпользователь тоже считается менеджером, чтобы админ мог работать через API
        return self.role == self.Role.MANAGER or self.is_superuser

    def __str__(self):
        return self.username
