from django import forms
from django.utils import timezone
from .models import Order, Product, Tag


class TagChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.name


class ProductForm(forms.ModelForm):
    tags = TagChoiceField(
        queryset=Tag.objects.all().order_by('name'),
        required=False,
        label='Теги товара',
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select gastronom-select',
            'data-placeholder': 'Выберите теги товара'
        }),
        help_text='Можно выбрать несколько тегов.'
    )

    class Meta:
        model = Product

        fields = [
            'title',
            'category',
            'country',
            'text',
            'price',
            'sale_price',
            'stock',
            'status',
            'image',
            'tags',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название товара'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'country': forms.Select(
                choices=[
                    ('', '— Выберите страну —'),
                    ('Россия', 'Россия'),
                    ('Беларусь', 'Беларусь'),
                    ('Казахстан', 'Казахстан'),
                    ('Армения', 'Армения'),
                    ('Азербайджан', 'Азербайджан'),
                    ('Узбекистан', 'Узбекистан'),
                    ('Китай', 'Китай'),
                    ('Индия', 'Индия'),
                    ('Турция', 'Турция'),
                    ('Иран', 'Иран'),
                    ('Египет', 'Египет'),
                    ('Сербия', 'Сербия'),
                    ('Германия', 'Германия'),
                    ('Франция', 'Франция'),
                    ('Италия', 'Италия'),
                    ('Испания', 'Испания'),
                    ('Греция', 'Греция'),
                    ('Бразилия', 'Бразилия'),
                    ('Аргентина', 'Аргентина'),
                    ('Эквадор', 'Эквадор'),
                    ('Вьетнам', 'Вьетнам'),
                    ('Таиланд', 'Таиланд'),
                    ('Индонезия', 'Индонезия'),
                    ('ЮАР', 'ЮАР'),
                ],
                attrs={'class': 'form-select'}
            ),

            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Введите описание товара'
            }),

            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01',
                'min': '0'
            }),

            'sale_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите акционную цену',
                'step': '0.01',
                'min': '0.01'
            }),

            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'Количество товара'
            }),

            'status': forms.Select(attrs={
                'class': 'form-select'
            }),

            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }

        labels = {
            'title': 'Название товара',
            'category': 'Категория',
            'country': 'Страна происхождения',
            'text': 'Описание товара',
            'price': 'Обычная цена, ₽',
            'sale_price': 'Акционная цена, ₽',
            'stock': 'Количество на складе',
            'status': 'Статус товара',
            'image': 'Изображение товара',
        }

        help_texts = {
            'category': 'Выберите категорию товара.',
            'sale_price': (
                'Оставьте пустым, если товар '
                'не участвует в акции.'
            ),
            'stock': 'Укажите доступное количество товара.',
            'image': (
                'При редактировании можно оставить '
                'текущее изображение.'
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        category_field = self.fields['category']

        if isinstance(category_field, forms.ModelChoiceField):
            category_field.empty_label = (
                '— Выберите категорию —'
            )

        # Страна происхождения
        country_widget = self.fields['country'].widget
        current_country = self.instance.country

        if isinstance(country_widget, forms.Select):
            choices = list(country_widget.choices)

            if current_country and current_country not in dict(choices):
                choices.append(
                    (current_country, current_country)
                )

            country_widget.choices = choices

    def clean_title(self):
        title = self.cleaned_data['title'].strip()

        if len(title) < 10:
            raise forms.ValidationError(
                'Название не должно быть короче 10 символов.'
            )

        return title

    def clean_price(self):
        price = self.cleaned_data['price']

        if price < 0:
            raise forms.ValidationError(
                'Цена не может быть отрицательной.'
            )

        return price

    def clean_stock(self):
        stock = self.cleaned_data['stock']

        if stock is not None and stock < 0:
            raise forms.ValidationError(
                'Количество товара не может быть отрицательным.'
            )

        return stock

    def clean(self):
        cleaned_data = super().clean()

        price = cleaned_data.get('price')
        sale_price = cleaned_data.get('sale_price')

        if sale_price is not None:
            if sale_price <= 0:
                self.add_error(
                    'sale_price',
                    'Акционная цена должна быть больше нуля.'
                )

            elif price is not None and sale_price >= price:
                self.add_error(
                    'sale_price',
                    'Акционная цена должна быть ниже обычной цены.'
                )

        return cleaned_data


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