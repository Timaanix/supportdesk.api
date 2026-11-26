from django.db.models import Count
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from .filters import TicketFilter
from .models import Category, Comment, Ticket
from .permissions import CanViewTicket, TicketPermission
from .serializers import (
    CategorySerializer,
    CommentSerializer,
    TicketSerializer,
    TicketStatsSerializer,
    TicketUpdateSerializer,
)

@extend_schema_view(
    list=extend_schema(
        summary="Список обращений",
        description=(
            "пользователь видит только свои обращения менеджер видит все. "
            "фильтры: `status` `category` поиск по названию `search` "
            "сортировка: `ordering=created_at` или `ordering=-created_at`."
        ),
    ),
    create=extend_schema(summary="создать обращение"),
    retrieve=extend_schema(summary="детали обращения"),
    partial_update=extend_schema(
        summary="изменить обращение / статус",
        description=(
            "автор может менять `title`, `description`, `category`, пока статус `new` "
            "менеджер меняет `status` и `assigned_to`"
        ),
        request=TicketUpdateSerializer,
        responses=TicketSerializer,
    ),
    destroy=extend_schema(summary="удалить обращение (только автор только новое)"),
)
class TicketViewSet(viewsets.ModelViewSet):
    queryset = Ticket.objects.select_related("category", "author", "assigned_to")
    permission_classes = [permissions.IsAuthenticated, TicketPermission]
    filterset_class = TicketFilter
    search_fields = ["title"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if self.action in ("list", "stats") and not user.is_manager:
            queryset = queryset.filter(author=user)
        return queryset

    def get_serializer_class(self):
        if self.action == "partial_update":
            return TicketUpdateSerializer
        if self.action == "stats":
            return TicketStatsSerializer
        return TicketSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @extend_schema(summary="Статистика по статусам", responses=TicketStatsSerializer)
    @action(detail=False, methods=["get"], filter_backends=[])
    def stats(self, request):
        rows = self.get_queryset().order_by().values_list("status").annotate(count=Count("id"))
        counts = dict(rows)
        data = {status: counts.get(status, 0) for status, _ in Ticket.Status.choices}
        data["total"] = sum(data.values())
        return Response(data)

@extend_schema_view(
    get=extend_schema(summary="комментарии обращения"),
    post=extend_schema(summary="добавить комментарий"),
)
class CommentListCreateView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated, CanViewTicket]

    def get_ticket(self):
        ticket = get_object_or_404(Ticket, pk=self.kwargs["ticket_id"])
        self.check_object_permissions(self.request, ticket)
        return ticket

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Comment.objects.none()
        ticket = self.get_ticket()
        return Comment.objects.filter(ticket=ticket).select_related("author")

    def create(self, request, *args, **kwargs):
        self.ticket = self.get_ticket()
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(author=self.request.user, ticket=self.ticket)

class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None
    filter_backends = []
