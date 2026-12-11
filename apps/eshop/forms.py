from django import forms
from django.utils import timezone
from .models import Order
from eshop.models import Product


class ProductForm(forms.ModelForm):
    tags_input = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите теги через запятую'
        }),
        label="Теги",
        help_text="можно указать несколько тегов",
    )

    class Meta:
        model = Product
        fields = ['title', 'category', 'text', 'price', 'image']
        
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': "Максимальная длина 200 символов"
            }),
            'text': forms.Textarea(attrs={
                'rows': 3,
                'cols': 20
            }),
            'price': forms.NumberInput(attrs={
                'placeholder': '0.00',
                'step': '0.01'
            }),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'image': forms.FileInput(attrs={'class': 'form-control'})
        }

        # ПЕРЕНЕСЕНО ВНУТРЬ CLASS META (иначе Django их не увидит)
        labels = {
            'title': 'Название товара:',
            'text': 'Описание товара:',
            'category': 'Категория:',
            'price': 'Цена',
            'image': 'Картинка товара'
        }

        help_texts = {
            'category': "- можно выбрать только одну категорию",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = "- Категория -" # type: ignore

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 10:
            raise forms.ValidationError("Название не должно быть короче 10 символов.")
        return title

    def clean_tags_input(self):
        tags_data = self.cleaned_data.get('tags_input') or ''
        tag_names = [
            tag_name.strip().lower()
            for tag_name in tags_data.split(',')
            if tag_name.strip()
        ]
        return tag_names


class CheckoutForm(forms.ModelForm):
    """Форма оформления заказа и доставки."""

    DELIVERY_TIME_CHOICES = (
        ('', 'Выберите время доставки'),
        ('09:00–12:00', '09:00–12:00'),
        ('12:00–15:00', '12:00–15:00'),
        ('15:00–18:00', '15:00–18:00'),
        ('18:00–21:00', '18:00–21:00'),
    )

    delivery_time = forms.ChoiceField(
        choices=DELIVERY_TIME_CHOICES,
        required=False,
        label='Время доставки'
    )

    class Meta:
        model = Order

        fields = [
            'customer_name',
            'phone',
            'delivery_method',
            'city',
            'street',
            'house',
            'apartment',
            'entrance',
            'floor',
            'delivery_date',
            'delivery_time',
            'delivery_comment',
            'payment_method',
        ]

        widgets = {
            'customer_name': forms.TextInput(
                attrs={'placeholder': 'Имя и фамилия'}
            ),
            'phone': forms.TextInput(
                attrs={
                    'type': 'tel',
                    'placeholder': '+7 (___) ___-__-__'
                }
            ),
            'city': forms.TextInput(
                attrs={'placeholder': 'Город'}
            ),
            'street': forms.TextInput(
                attrs={'placeholder': 'Улица'}
            ),
            'house': forms.TextInput(
                attrs={'placeholder': 'Дом'}
            ),
            'apartment': forms.TextInput(
                attrs={'placeholder': 'Квартира'}
            ),
            'entrance': forms.TextInput(
                attrs={'placeholder': 'Подъезд'}
            ),
            'floor': forms.TextInput(
                attrs={'placeholder': 'Этаж'}
            ),
            'delivery_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'delivery_comment': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Комментарий к заказу'
                }
            ),
            'delivery_method': forms.RadioSelect(),
            'payment_method': forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['customer_name'].required = True
        self.fields['phone'].required = True

        self.fields['delivery_date'].widget.attrs['min'] = (
            timezone.localdate().isoformat()
        )

        for field in self.fields.values():

            if isinstance(field.widget, forms.RadioSelect):
                field.widget.attrs['class'] = 'form-check-input'

            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'

            else:
                field.widget.attrs['class'] = 'form-control'

    def clean_phone(self):

        phone = self.cleaned_data['phone'].strip()

        digits = ''.join(
            character for character in phone
            if character.isdigit()
        )

        if (
            len(digits) != 11
            or digits[0] not in ('7', '8')
        ):
            raise forms.ValidationError(
                'Введите корректный номер телефона.'
            )

        return '+7' + digits[1:]

    def clean(self):

        cleaned_data = super().clean()

        delivery_method = cleaned_data.get('delivery_method')

        if delivery_method == 'courier':

            required_fields = {
                'city': 'Укажите город доставки.',
                'street': 'Укажите улицу.',
                'house': 'Укажите номер дома.',
                'delivery_date': 'Выберите дату доставки.',
                'delivery_time': 'Выберите время доставки.',
            }

            for field_name, error_message in required_fields.items():

                if not cleaned_data.get(field_name):
                    if field_name not in self.errors:
                        self.add_error(
                            field_name,
                            error_message
                        )

        elif delivery_method == 'pickup':

            for field_name in [
                'city',
                'street',
                'house',
                'apartment',
                'entrance',
                'floor',
                'delivery_time',
            ]:
                cleaned_data[field_name] = ''

            cleaned_data['delivery_date'] = None

        delivery_date = cleaned_data.get('delivery_date')

        if delivery_date and delivery_date < timezone.localdate():
            self.add_error(
                'delivery_date',
                'Дата доставки не может быть в прошлом.'
            )

        return cleaned_data