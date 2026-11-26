from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "is_active", "date_joined")
    list_filter = ("role", "is_active")
    search_fields = ("username", "email")

    # менеджера создаём здесь: просто выбираем роль "Менеджер поддержки"
    fieldsets = DjangoUserAdmin.fieldsets + (("Роль в SupportDesk", {"fields": ("role",)}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("Дополнительно", {"fields": ("email", "role")}),
    )
