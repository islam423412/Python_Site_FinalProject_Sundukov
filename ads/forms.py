from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Ad, Review


# --- ФОРМА РЕГИСТРАЦИИ ---
class RegistrationForm(UserCreationForm):
    """Регистрация с Bootstrap-классами на полях."""

    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'you@example.com',
        }),
        label='Email',
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Придумайте имя пользователя',
        })
        self.fields['username'].label = 'Имя пользователя'
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Минимум 8 символов',
        })
        self.fields['password1'].label = 'Пароль'
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Повторите пароль',
        })
        self.fields['password2'].label = 'Подтверждение пароля'


# --- ФОРМА СОЗДАНИЯ ОБЪЯВЛЕНИЯ ---
class AdForm(forms.ModelForm):
    """
    Форма для создания и редактирования объявления.
    """

    # Переопределяем поле contact_info, чтобы сделать его текстовой областью
    contact_info = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Пример: Telegram: @username, Телефон: +7999...'
        }),
        label='Контактная информация'
    )

    class Meta:
        model = Ad
        # --- ИСПРАВЛЕНО: Это список в квадратных скобках, а не строка ---
        fields = [
            'title',
            'description',
            'price',
            'location',
            'contact_info',
            'image',
        ]

        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'price': forms.NumberInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


# --- ФОРМА ДОБАВЛЕНИЯ ОТЗЫВА ---
class ReviewForm(forms.ModelForm):
    """
    Форма для добавления отзыва к объявлению.
    """
    rating = forms.ChoiceField(
        choices=[(i, str(i)) for i in range(1, 6)],  # Оценки от 1 до 5
        widget=forms.RadioSelect,
        initial=5,
        label='Оценка'
    )

    class Meta:
        model = Review
        fields = ['text', 'rating']

        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Расскажите о своем опыте аренды...'
            }),
        }