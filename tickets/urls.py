from django.urls import include, path
from rest_framework.routers import SimpleRouter
from .views import CategoryListView, CommentListCreateView, TicketViewSet

router = SimpleRouter()
router.register("tickets", TicketViewSet, basename="ticket")

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("tickets/<int:ticket_id>/comments/", CommentListCreateView.as_view(), name="ticket-comments"),
    path("", include(router.urls)),
]
