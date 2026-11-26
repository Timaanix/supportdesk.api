from django_filters import rest_framework as filters
from .models import Category, Ticket

class TicketFilter(filters.FilterSet):
    status = filters.ChoiceFilter(choices=Ticket.Status.choices)
    category = filters.ModelChoiceFilter(queryset=Category.objects.all())

    class Meta:
        model = Ticket
        fields = ["status", "category"]
