from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import AdForm, ReviewForm
from .models import Ad


class AdListView(ListView):
    """Отображение списка объявлений с поиском"""
    model = Ad
    template_name = 'ads/ad_list.html'
    context_object_name = 'ads'
    paginate_by = 10

    def get_queryset(self):
        """Фильтрация объявлений по поиску, локации и максимальной цене"""
        query = self.request.GET.get('q')
        location_filter = self.request.GET.get('location')
        price_max = self.request.GET.get('price')

        # Показываем только опубликованные
        queryset = Ad.objects.filter(status='published').order_by('-created_at')

        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) | Q(description__icontains=query)
            )

        if location_filter:
            queryset = queryset.filter(location__icontains=location_filter)

        if price_max:
            try:
                queryset = queryset.filter(price__lte=float(price_max))
            except (ValueError, TypeError):
                pass

        return queryset

    def get_context_data(self, **kwargs):
        """Добавляем контекст и расчёт рейтинга для карточек"""
        context = super().get_context_data(**kwargs)
        context['user_authenticated'] = self.request.user.is_authenticated

        # Сохраняем GET-параметры для пагинации
        params = self.request.GET.copy()
        params.pop('page', None)
        context['query_string'] = params.urlencode()

        # Расчёт среднего рейтинга для каждого объявления в списке
        ads_to_rate = context.get('ads', []) or context.get('object_list', [])
        for ad in ads_to_rate:
            reviews_count = ad.reviews.count()
            avg_rating = None
            if reviews_count > 0:
                avg_val = ad.reviews.aggregate(avg=Avg('rating'))['avg']
                if avg_val:
                    avg_rating = round(avg_val, 1)
            setattr(ad, 'avg_rating', avg_rating)

        return context


class AdDetailView(DetailView):
    """Детальный просмотр одного объявления"""
    model = Ad
    template_name = 'ads/ad_detail.html'
    context_object_name = 'ad'

    def get_queryset(self):
        """Скрытые объявления видят только автор и персонал"""
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return queryset
        if user.is_authenticated:
            return queryset.filter(Q(status='published') | Q(author=user))
        return queryset.filter(status='published')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ad = self.object

        # Список отзывов с авторами
        context['reviews'] = ad.reviews.select_related('author').order_by('-created_at')

        # Средний рейтинг
        avg_rating = ad.reviews.aggregate(avg=Avg('rating'))['avg']
        if avg_rating:
            context['reviews_avg'] = round(avg_rating, 1)
        else:
            context['reviews_avg'] = None

        # Форма отзыва всегда в контексте (рендерится только для авторизованных)
        if 'review_form' not in context:
            context['review_form'] = ReviewForm()

        # Контакты видны автору и персоналу
        user = self.request.user
        context['show_contact_info'] = (
            user.is_authenticated and (user == ad.author or user.is_staff)
        )

        return context

    def post(self, request, *args, **kwargs):
        """Обработка отправки отзыва"""
        self.object = self.get_object()
        form = ReviewForm(request.POST)

        if form.is_valid() and request.user.is_authenticated:
            review = form.save(commit=False)
            review.ad = self.object
            review.author = request.user
            review.save()
            return redirect('ad_detail', pk=self.object.pk)

        # Если форма не валидна, возвращаем контекст с ошибками
        context = self.get_context_data(review_form=form)
        return self.render_to_response(context)


class AdCreateView(LoginRequiredMixin, CreateView):
    """Создание нового объявления"""
    model = Ad
    form_class = AdForm
    template_name = 'ads/ad_form.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.status = 'moderation'
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('ad_list')


class AdUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование своего объявления"""
    model = Ad
    form_class = AdForm
    template_name = 'ads/ad_form.html'

    def test_func(self):
        obj = self.get_object()
        return obj.author == self.request.user or self.request.user.is_staff

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        raise PermissionDenied("У вас нет прав для редактирования этого объявления.")

    def get_success_url(self):
        return reverse_lazy('ad_list')

    def post(self, request, *args, **kwargs):
        """Обработка кнопки удаления из формы редактирования"""
        self.object = self.get_object()
        if 'delete_button' in request.POST:
            return redirect('ad_delete', pk=self.object.pk)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        # При редактировании обычным пользователем объявление уходит на повторную модерацию
        if not self.request.user.is_staff:
            form.instance.status = 'moderation'
        return super().form_valid(form)


class AdDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление своего объявления"""
    model = Ad
    template_name = 'ads/ad_confirm_delete.html'
    success_url = reverse_lazy('ad_list')

    def test_func(self):
        obj = self.get_object()
        return obj.author == self.request.user or self.request.user.is_staff

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        raise PermissionDenied("У вас нет прав для удаления этого объявления.")


# === Функциональные представления (Function Based Views) ===

def register_view(request):
    """Функция регистрации с автоматическим входом"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            return redirect('ad_list')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})


@staff_member_required
def moderation_queue(request):
    """Страница очереди на проверку (только для персонала)"""
    pending_ads = Ad.objects.filter(status='moderation').order_by('-created_at')
    return render(request, 'ads/moderation_queue.html', {'ads': pending_ads})


@staff_member_required
def approve_ad(request, pk):
    """Одобрение объявления (только POST)"""
    if request.method != 'POST':
        return redirect('moderation_queue')
    ad = get_object_or_404(Ad, pk=pk)
    ad.status = 'published'
    ad.save()
    return redirect('moderation_queue')


@staff_member_required
def reject_ad(request, pk):
    """Отклонение объявления (только POST)"""
    if request.method != 'POST':
        return redirect('moderation_queue')
    ad = get_object_or_404(Ad, pk=pk)
    ad.status = 'draft'
    ad.save()
    return redirect('moderation_queue')