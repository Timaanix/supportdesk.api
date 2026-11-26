from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from accounts.models import User
from .models import Category, Comment, Ticket

class BaseTicketTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", "alice@example.com", "pass12345")
        cls.bob = User.objects.create_user("bob", "bob@example.com", "pass12345")
        cls.manager = User.objects.create_user(
            "manager", "manager@example.com", "pass12345", role=User.Role.MANAGER
        )
        cls.tech, _ = Category.objects.get_or_create(name="Техническая проблема")
        cls.other, _ = Category.objects.get_or_create(name="Другое")

    def make_ticket(self, author, title="не работает вход", category=None, **kwargs):
        return Ticket.objects.create(
            title=title,
            description="Подробное описание проблемы",
            category=category or self.tech,
            author=author,
            **kwargs,
        )

    def detail_url(self, ticket):
        return reverse("ticket-detail", args=[ticket.pk])

class TicketCrudTests(BaseTicketTestCase):
    def test_requires_auth(self):
        response = self.client.get(reverse("ticket-list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_ticket(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("ticket-list"),
            {"title": "Забыл пароль", "description": "Не могу войти", "category": self.tech.pk},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "new")
        self.assertEqual(response.data["author"]["username"], "alice")

    def test_user_cannot_set_status_on_create(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(
            reverse("ticket-list"),
            {
                "title": "Тест",
                "description": "Описание",
                "category": self.tech.pk,
                "status": "resolved",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "new")

    def test_create_validation(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(reverse("ticket-list"), {"title": ""})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)
        self.assertIn("category", response.data)

    def test_author_can_edit_new_ticket(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.alice)
        response = self.client.patch(self.detail_url(ticket), {"title": "Новое название"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertEqual(ticket.title, "Новое название")

    def test_author_cannot_edit_ticket_in_progress(self):
        ticket = self.make_ticket(self.alice, status=Ticket.Status.IN_PROGRESS)
        self.client.force_authenticate(self.alice)
        response = self.client.patch(self.detail_url(ticket), {"title": "Хочу поменять"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_author_can_delete_new_ticket(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.alice)
        response = self.client.delete(self.detail_url(ticket))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Ticket.objects.filter(pk=ticket.pk).exists())

    def test_author_cannot_delete_ticket_in_progress(self):
        ticket = self.make_ticket(self.alice, status=Ticket.Status.IN_PROGRESS)
        self.client.force_authenticate(self.alice)
        response = self.client.delete(self.detail_url(ticket))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Ticket.objects.filter(pk=ticket.pk).exists())

    def test_manager_cannot_delete_ticket(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.manager)
        response = self.client.delete(self.detail_url(ticket))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_missing_ticket_returns_404(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("ticket-detail", args=[9999]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class TicketAccessTests(BaseTicketTestCase):
    def test_user_sees_only_own_tickets(self):
        self.make_ticket(self.alice, title="Тикет Алисы")
        self.make_ticket(self.bob, title="Тикет Боба")
        self.client.force_authenticate(self.alice)

        response = self.client.get(reverse("ticket-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [t["title"] for t in response.data["results"]]
        self.assertEqual(titles, ["Тикет Алисы"])

    def test_manager_sees_all_tickets(self):
        self.make_ticket(self.alice)
        self.make_ticket(self.bob)
        self.client.force_authenticate(self.manager)

        response = self.client.get(reverse("ticket-list"))
        self.assertEqual(response.data["count"], 2)

    def test_user_cannot_read_foreign_ticket(self):
        ticket = self.make_ticket(self.bob)
        self.client.force_authenticate(self.alice)
        response = self.client.get(self.detail_url(ticket))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_cannot_edit_foreign_ticket(self):
        ticket = self.make_ticket(self.bob)
        self.client.force_authenticate(self.alice)
        response = self.client.patch(self.detail_url(ticket), {"title": "Взлом"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        ticket.refresh_from_db()
        self.assertNotEqual(ticket.title, "Взлом")

    def test_user_cannot_delete_foreign_ticket(self):
        ticket = self.make_ticket(self.bob)
        self.client.force_authenticate(self.alice)
        response = self.client.delete(self.detail_url(ticket))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Ticket.objects.filter(pk=ticket.pk).exists())

    def test_manager_can_read_any_ticket(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.manager)
        response = self.client.get(self.detail_url(ticket))
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TicketStatusTests(BaseTicketTestCase):
    def test_user_cannot_change_status(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.alice)
        response = self.client.patch(self.detail_url(ticket), {"status": "resolved"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.NEW)

    def test_manager_changes_status(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.manager)
        response = self.client.patch(self.detail_url(ticket), {"status": "in_progress"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "in_progress")
        # менеджер, взявший обращение, назначается автоматически
        self.assertEqual(response.data["assigned_to"]["username"], "manager")

    def test_manager_cannot_edit_ticket_text(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.manager)
        response = self.client.patch(self.detail_url(ticket), {"title": "Подмена"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_status(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.manager)
        response = self.client.patch(self.detail_url(ticket), {"status": "closed"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_assign_only_to_manager(self):
        ticket = self.make_ticket(self.alice)
        self.client.force_authenticate(self.manager)
        response = self.client.patch(self.detail_url(ticket), {"assigned_to": self.bob.pk})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TicketFilterTests(BaseTicketTestCase):
    def setUp(self):
        self.make_ticket(self.alice, title="Не приходит письмо", category=self.other)
        self.make_ticket(self.alice, title="Ошибка 500 на сайте", status=Ticket.Status.IN_PROGRESS)
        self.make_ticket(self.alice, title="Сброс пароля", status=Ticket.Status.RESOLVED)
        self.make_ticket(self.bob, title="Ошибка у Боба")
        self.client.force_authenticate(self.alice)
        self.url = reverse("ticket-list")

    def test_filter_by_status(self):
        response = self.client.get(self.url, {"status": "in_progress"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Ошибка 500 на сайте")

    def test_filter_by_category(self):
        response = self.client.get(self.url, {"category": self.other.pk})
        self.assertEqual(response.data["count"], 1)

    def test_search_by_title(self):
        # ищем по куску слова: SQLite не умеет регистронезависимый поиск для кириллицы
        response = self.client.get(self.url, {"search": "шибка"})
        # чужой тикет с "Ошибка" в названии не должен попасть в выдачу
        self.assertEqual(response.data["count"], 1)

    def test_ordering(self):
        response = self.client.get(self.url, {"ordering": "created_at"})
        titles = [t["title"] for t in response.data["results"]]
        self.assertEqual(titles[0], "Не приходит письмо")

        response = self.client.get(self.url, {"ordering": "-created_at"})
        titles = [t["title"] for t in response.data["results"]]
        self.assertEqual(titles[0], "Сброс пароля")

    def test_pagination(self):
        response = self.client.get(self.url, {"page_size": 2})
        self.assertEqual(response.data["count"], 3)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNotNone(response.data["next"])

    def test_invalid_filter_value(self):
        response = self.client.get(self.url, {"status": "unknown"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_stats_counts_only_own_tickets(self):
        response = self.client.get(reverse("ticket-stats"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data, {"new": 1, "in_progress": 1, "resolved": 1, "total": 3}
        )

    def test_stats_for_manager_counts_everything(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get(reverse("ticket-stats"))
        self.assertEqual(response.data["total"], 4)

class CommentTests(BaseTicketTestCase):
    def setUp(self):
        self.ticket = self.make_ticket(self.alice)
        self.url = reverse("ticket-comments", args=[self.ticket.pk])

    def test_author_can_comment(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(self.url, {"text": "Добавляю детали"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["author"]["username"], "alice")
        self.assertEqual(Comment.objects.filter(ticket=self.ticket).count(), 1)

    def test_manager_can_comment_and_author_sees_it(self):
        self.client.force_authenticate(self.manager)
        self.client.post(self.url, {"text": "Уже смотрим"})

        self.client.force_authenticate(self.alice)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["text"], "Уже смотрим")

    def test_author_can_comment_when_ticket_in_progress(self):
        self.ticket.status = Ticket.Status.IN_PROGRESS
        self.ticket.save()
        self.client.force_authenticate(self.alice)
        response = self.client.post(self.url, {"text": "Ответ на вопрос менеджера"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_stranger_cannot_read_or_write_comments(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.post(self.url, {"text": "Чужой комментарий"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Comment.objects.count(), 0)

    def test_empty_comment(self):
        self.client.force_authenticate(self.alice)
        response = self.client.post(self.url, {"text": "   "})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_comments_of_missing_ticket(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("ticket-comments", args=[9999]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

class CategoryTests(BaseTicketTestCase):
    def test_list_categories(self):
        self.client.force_authenticate(self.alice)
        response = self.client.get(reverse("category-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [c["name"] for c in response.data]
        self.assertIn("Техническая проблема", names)
        self.assertIn("Аккаунт", names)
