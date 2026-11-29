from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Ad


class AdModelTest(TestCase):
    """Тесты модели объявления."""

    def setUp(self):
        self.user = User.objects.create_user(username='author', password='pass123')
        self.ad = Ad.objects.create(
            title='Вечернее платье',
            description='Отличное платье на выпускной',
            price=1500.00,
            location='Москва',
            contact_info='+7 999 123 45 67',
            author=self.user,
            status='moderation',
        )

    def test_ad_creation(self):
        """Объявление создаётся со статусом 'moderation' по умолчанию."""
        self.assertEqual(self.ad.status, 'moderation')
        self.assertEqual(self.ad.author, self.user)
        self.assertEqual(self.ad.title, 'Вечернее платье')
        self.assertIsNotNone(self.ad.created_at)

    def test_ad_str(self):
        """Строковое представление объявления — его заголовок."""
        self.assertEqual(str(self.ad), 'Вечернее платье')

    def test_ad_get_absolute_url(self):
        """Метод get_absolute_url возвращает путь к детальной странице."""
        self.assertEqual(self.ad.get_absolute_url(), f'/ad/{self.ad.pk}/')


class AdListViewTest(TestCase):
    """Тесты списка объявлений и поиска."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='author', password='pass123')
        Ad.objects.create(
            title='Костюм для жениха',
            description='Классический чёрный костюм',
            price=3000.00,
            location='Москва',
            contact_info='+7 999 111 22 33',
            author=self.user,
            status='published',
        )
        Ad.objects.create(
            title='Платье для невесты',
            description='Белое свадебное платье',
            price=5000.00,
            location='Санкт-Петербург',
            contact_info='+7 999 444 55 66',
            author=self.user,
            status='published',
        )
        Ad.objects.create(
            title='Черновик без публикации',
            description='Не опубликовано',
            price=100.00,
            location='Москва',
            contact_info='+7 999 000 00 00',
            author=self.user,
            status='draft',
        )

    def test_ad_list_shows_only_published(self):
        """На главной странице отображаются только опубликованные объявления."""
        response = self.client.get(reverse('ad_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Костюм для жениха')
        self.assertContains(response, 'Платье для невесты')
        self.assertNotContains(response, 'Черновик без публикации')

    def test_ad_search_by_title(self):
        """Поиск по названию фильтрует объявления."""
        response = self.client.get(reverse('ad_list'), {'q': 'Костюм'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Костюм для жениха')
        self.assertNotContains(response, 'Платье для невесты')

    def test_ad_search_by_description(self):
        """Поиск по описанию фильтрует объявления."""
        response = self.client.get(reverse('ad_list'), {'q': 'свадебное'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Платье для невесты')
        self.assertNotContains(response, 'Костюм для жениха')

    def test_ad_search_by_location(self):
        """Поиск по локации фильтрует объявления."""
        response = self.client.get(reverse('ad_list'), {'location': 'Санкт-Петербург'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Платье для невесты')
        self.assertNotContains(response, 'Костюм для жениха')


class AdCreateViewTest(TestCase):
    """Тесты создания объявления."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='author', password='pass123')
        self.client.login(username='author', password='pass123')

    def test_create_ad_requires_auth(self):
        """Неавторизованный пользователь не может создать объявление."""
        self.client.logout()
        response = self.client.get(reverse('ad_create'))
        self.assertRedirects(response, '/login/?next=/ad/create/')

    def test_create_ad_sets_moderation_status(self):
        """Созданное объявление попадает на модерацию."""
        response = self.client.post(reverse('ad_create'), {
            'title': 'Новое объявление',
            'description': 'Описание нового объявления',
            'price': '2000.00',
            'location': 'Казань',
            'contact_info': '+7 999 777 88 99',
        })
        self.assertRedirects(response, reverse('ad_list'))
        ad = Ad.objects.get(title='Новое объявление')
        self.assertEqual(ad.status, 'moderation')
        self.assertEqual(ad.author, self.user)


class AdEditPermissionTest(TestCase):
    """Тесты прав доступа при редактировании объявления."""

    def setUp(self):
        self.client = Client()
        self.author = User.objects.create_user(username='author', password='pass123')
        self.other = User.objects.create_user(username='other', password='pass123')
        self.staff = User.objects.create_user(
            username='staff', password='pass123', is_staff=True
        )
        self.ad = Ad.objects.create(
            title='Редактируемое объявление',
            description='Описание',
            price=1000.00,
            location='Москва',
            contact_info='+7 999 123 45 67',
            author=self.author,
            status='published',
        )

    def test_author_can_edit_own_ad(self):
        """Автор может редактировать своё объявление."""
        self.client.login(username='author', password='pass123')
        response = self.client.get(reverse('ad_edit', args=[self.ad.pk]))
        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_edit_ad(self):
        """Чужой пользователь не может редактировать чужое объявление."""
        self.client.login(username='other', password='pass123')
        response = self.client.get(reverse('ad_edit', args=[self.ad.pk]))
        self.assertEqual(response.status_code, 403)

    def test_staff_can_edit_any_ad(self):
        """Сотрудник может редактировать любое объявление."""
        self.client.login(username='staff', password='pass123')
        response = self.client.get(reverse('ad_edit', args=[self.ad.pk]))
        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_redirected_to_login(self):
        """Неавторизованный пользователь перенаправляется на логин."""
        response = self.client.get(reverse('ad_edit', args=[self.ad.pk]))
        self.assertRedirects(response, f'/login/?next=/ad/{self.ad.pk}/edit/')


class ModerationViewTest(TestCase):
    """Тесты интерфейса модерации."""

    def setUp(self):
        self.client = Client()
        self.staff = User.objects.create_user(
            username='staff', password='pass123', is_staff=True
        )
        self.user = User.objects.create_user(username='user', password='pass123')
        self.pending_ad = Ad.objects.create(
            title='На модерации',
            description='Ожидает проверки',
            price=1000.00,
            location='Москва',
            contact_info='+7 999 000 00 00',
            author=self.user,
            status='moderation',
        )

    def test_moderation_queue_requires_staff(self):
        """Очередь модерации доступна только персоналу."""
        self.client.login(username='user', password='pass123')
        response = self.client.get(reverse('moderation_queue'))
        self.assertEqual(response.status_code, 302)  # redirect to login

    def test_staff_sees_moderation_queue(self):
        """Сотрудник видит объявления на модерации."""
        self.client.login(username='staff', password='pass123')
        response = self.client.get(reverse('moderation_queue'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'На модерации')

    def test_approve_ad_publishes(self):
        """Одобрение переводит объявление в статус published."""
        self.client.login(username='staff', password='pass123')
        response = self.client.post(reverse('approve_ad', args=[self.pending_ad.pk]))
        self.assertRedirects(response, reverse('moderation_queue'))
        self.pending_ad.refresh_from_db()
        self.assertEqual(self.pending_ad.status, 'published')

    def test_reject_ad_sets_draft(self):
        """Отклонение переводит объявление в статус draft."""
        self.client.login(username='staff', password='pass123')
        response = self.client.post(reverse('reject_ad', args=[self.pending_ad.pk]))
        self.assertRedirects(response, reverse('moderation_queue'))
        self.pending_ad.refresh_from_db()
        self.assertEqual(self.pending_ad.status, 'draft')


class AdDetailContactTest(TestCase):
    """Тесты видимости контактной информации."""

    def setUp(self):
        self.client = Client()
        self.author = User.objects.create_user(username='author', password='pass123')
        self.ad = Ad.objects.create(
            title='Объявление с контактами',
            description='Описание',
            price=1000.00,
            location='Москва',
            contact_info='+7 999 123 45 67',
            author=self.author,
            status='published',
        )

    def test_contacts_hidden_for_anonymous(self):
        """Анонимный пользователь не видит контакты."""
        response = self.client.get(reverse('ad_detail', args=[self.ad.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '+7 999 123 45 67')

    def test_contacts_shown_to_author(self):
        """Автор видит свои контакты."""
        self.client.login(username='author', password='pass123')
        response = self.client.get(reverse('ad_detail', args=[self.ad.pk]))
        self.assertContains(response, '+7 999 123 45 67')

    def test_contacts_shown_to_staff(self):
        """Сотрудник видит контакты любого объявления."""
        staff = User.objects.create_user(
            username='staff', password='pass123', is_staff=True
        )
        self.client.login(username='staff', password='pass123')
        response = self.client.get(reverse('ad_detail', args=[self.ad.pk]))
        self.assertContains(response, '+7 999 123 45 67')
