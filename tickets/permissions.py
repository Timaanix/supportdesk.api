from rest_framework import permissions
from .models import Ticket

class CanViewTicket(permissions.BasePermission):
    """обращение видит его автор или менеджер больше никто даже если знает id"""

    message = "у вас нет доступа к этому обращению"

    def has_object_permission(self, request, view, obj):
        return request.user.is_manager or obj.author_id == request.user.id

class TicketPermission(CanViewTicket):
    """
    правила для /api/tickets/{id}/:
    - читать: автор и менеджер,
    - PATCH: менеджер (статус) или автор пока обращение новое,
    - DELETE: только автор и только пока обращение новое.
    """

    def has_object_permission(self, request, view, obj):
        if not super().has_object_permission(request, view, obj):
            return False

        if request.method in permissions.SAFE_METHODS:
            return True

        is_author = obj.author_id == request.user.id

        if request.method == "DELETE":
            if not is_author:
                self.message = "удалить обращение может только его автор"
                return False
            if obj.status != Ticket.Status.NEW:
                self.message = "удалить можно только обращение со статусом «новое»"
                return False
            return True

        if request.user.is_manager:
            return True
        if obj.status != Ticket.Status.NEW:
            self.message = "обращение уже в работе или решено редактировать его нельзя"
            return False
        return True
