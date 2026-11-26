import os
from django.core.management.base import BaseCommand
from accounts.models import User

class Command(BaseCommand):
    help = (
        "cоздаёт суперпользователя из DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD, "
        "если его ещё нет нужна для деплоя на Render без доступа к консоли"
    )

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if not username or not password:
            self.stdout.write("DJANGO_SUPERUSER_* не заданы, пропускаю.")
            return

        if User.objects.filter(username=username).exists():
            self.stdout.write(f"Пользователь {username} уже существует.")
            return

        User.objects.create_superuser(
            username=username, email=email, password=password, role=User.Role.MANAGER
        )
        self.stdout.write(self.style.SUCCESS(f"Суперпользователь {username} создан."))
