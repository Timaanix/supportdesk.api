from django.contrib import admin
from .models import Category, Comment, Ticket

class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "category", "status", "author", "assigned_to", "created_at")
    list_filter = ("status", "category")
    search_fields = ("title", "author__username")
    inlines = [CommentInline]

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "author", "created_at")
