from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from accounts.models import User
from accounts.serializers import UserShortSerializer
from .models import Category, Comment, Ticket

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name")

class TicketSerializer(serializers.ModelSerializer):
    """чтение обращения и создание (на создании пользователь задаёт только title/description/category)"""

    author = UserShortSerializer(read_only=True)
    assigned_to = UserShortSerializer(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id",
            "title",
            "description",
            "category",
            "category_name",
            "status",
            "author",
            "assigned_to",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "status", "created_at", "updated_at")

class TicketUpdateSerializer(serializers.ModelSerializer):
    """
    Для PATCH поля общие но кто что может менять проверяем в validate()
    пользователь - title/description/category, менеджер - status/assigned_to.
    """
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), allow_null=True, required=False
    )

    class Meta:
        model = Ticket
        fields = ("title", "description", "category", "status", "assigned_to")

    def validate_assigned_to(self, value):
        if value is not None and not value.is_manager:
            raise serializers.ValidationError("назначить обращение можно только менеджеру поддержки")
        return value

    def validate(self, attrs):
        user = self.context["request"].user

        if user.is_manager:
            if {"title", "description", "category"} & attrs.keys():
                raise PermissionDenied(
                    "менеджер поддержки может менять только статус и исполнителя обращения"
                )
        elif {"status", "assigned_to"} & attrs.keys():
            raise PermissionDenied("менять статус и исполнителя может только менеджер поддержки")

        return attrs

    def update(self, instance, validated_data):
        if (
            validated_data.get("status") == Ticket.Status.IN_PROGRESS
            and instance.assigned_to is None
            and "assigned_to" not in validated_data
        ):
            validated_data["assigned_to"] = self.context["request"].user
        return super().update(instance, validated_data)

    def to_representation(self, instance):
        return TicketSerializer(instance, context=self.context).data

class TicketStatsSerializer(serializers.Serializer):
    new = serializers.IntegerField()
    in_progress = serializers.IntegerField()
    resolved = serializers.IntegerField()
    total = serializers.IntegerField()

class CommentSerializer(serializers.ModelSerializer):
    author = UserShortSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "ticket", "author", "text", "created_at")
        read_only_fields = ("id", "ticket", "created_at")
