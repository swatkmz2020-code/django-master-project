from django.contrib import admin
from django.db import transaction
from django.db.models import F
from django.utils.html import format_html

from eshop.models import Category, Comment, Product, Tag, Order, OrderItem


# Управление товарами

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'category',
        'price',
        'sale_price',
        'discount_display',
        'stock',
        'availability',
        'status',
        'author',
        'created_at',
    )

    list_filter = (
        'status',
        'category',
        'country',
        'stock',
    )

    list_editable = (
        'price',
        'sale_price',
        'stock',
    )

    search_fields = ('title', 'text')

    filter_horizontal = ('tags',)

    fields = (
        'title',
        'category',
        'country',
        'tags',
        'image',
        'text',
        'price',
        'sale_price',
        'stock',
        'status',
    )

    # Отображение скидки

    @admin.display(description='Скидка')
    def discount_display(self, obj):

        if obj.is_on_sale:
            return format_html(
                '<span style="color: #c99a32; '
                'font-weight: bold;">−{}%</span>',
                obj.discount_percent
            )

        return '—'

    # Наличие товара на складе

    @admin.display(
        description='В наличии',
        boolean=True
    )
    def availability(self, obj):
        return obj.stock > 0

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def save_model(self, request, obj, form, change):

        if not change:
            obj.author = request.user

        super().save_model(request, obj, form, change)


# Управление категориями товаров

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        'image_preview',
        'name',
        'slug',
    )

    list_display_links = (
        'image_preview',
        'name',
    )

    search_fields = ('name', 'slug')

    ordering = ('name',)

    list_per_page = 25

    fields = (
        'name',
        'slug',
        'image',
        'image_preview',
    )

    readonly_fields = (
        'slug',
        'image_preview',
    )

    # Предварительный просмотр изображения

    @admin.display(description='Изображение категории')
    def image_preview(self, obj):

        if obj.image:

            return format_html(
                '<img src="{}" style="'
                'width: 120px; '
                'height: 90px; '
                'object-fit: contain; '
                'background: #ffffff; '
                'border: 1px solid #c99a32; '
                'border-radius: 8px; '
                'padding: 5px;">',
                obj.image.url
            )

        return 'Нет изображения'


# Регистрация остальных моделей

admin.site.register(Tag)
admin.site.register(Comment)


# Позиции заказа

class OrderItemInline(admin.TabularInline):

    model = OrderItem

    extra = 0

    can_delete = False

    fields = (
        'product',
        'product_title',
        'price',
        'quantity',
        'total_price',
    )

    readonly_fields = (
        'product',
        'product_title',
        'price',
        'quantity',
        'total_price',
    )

    def has_add_permission(self, request, obj=None):
        return False


# Заказы покупателей

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'order_number',
        'user',
        'customer_name',
        'phone',
        'delivery_method',
        'delivery_date',
        'order_final_price',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'delivery_method',
        'payment_method',
        'delivery_date',
        'created_at',
        'is_archived',
        'is_hidden',
    )

    search_fields = (
        '=id',
        'user__username',
        'user__email',
        'customer_name',
        'phone',
        'city',
        'street',
    )

    readonly_fields = (
        'order_number',
        'user',
        'total_price',
        'delivery_cost',
        'order_final_price',
        'stock_deducted',
        'is_archived',
        'is_hidden',
        'created_at',
        'updated_at',
    )

    fieldsets = (
        (
            'Основная информация',
            {
                'fields': (
                    'order_number',
                    'user',
                    'status',
                )
            }
        ),
        (
            'Контактные данные покупателя',
            {
                'fields': (
                    'customer_name',
                    'phone',
                )
            }
        ),
        (
            'Получение заказа',
            {
                'fields': (
                    'delivery_method',
                    'delivery_date',
                    'delivery_time',
                )
            }
        ),
        (
            'Адрес доставки',
            {
                'fields': (
                    'city',
                    'street',
                    ('house', 'apartment'),
                    ('entrance', 'floor'),
                    'delivery_comment',
                )
            }
        ),
        (
            'Оплата и стоимость заказа',
            {
                'fields': (
                    'payment_method',
                    'total_price',
                    'delivery_cost',
                    'order_final_price',
                )
            }
        ),
        (
            'Складской учёт и история',
            {
                'fields': (
                    'stock_deducted',
                    'is_archived',
                    'is_hidden',
                ),
                'classes': ('collapse',),
            }
        ),
        (
            'Дата создания и обновления',
            {
                'fields': (
                    'created_at',
                    'updated_at',
                ),
                'classes': ('collapse',),
            }
        ),
    )

    list_per_page = 25

    ordering = ('-created_at',)

    date_hierarchy = 'created_at'

    inlines = [OrderItemInline]

    # Номер заказа

    @admin.display(
        description='Номер заказа',
        ordering='id'
    )
    def order_number(self, obj):
        return obj.number

    # Итоговая стоимость с доставкой

    @admin.display(
        description='Итого к оплате'
    )
    def order_final_price(self, obj):
        return f'{obj.final_price:.2f} ₽'

    # Сохранение заказа и складской учёт

    @transaction.atomic
    def save_model(self, request, obj, form, change):

        if change:

            previous_order = Order.objects.select_for_update().get(
                pk=obj.pk
            )

            # Сохраняем актуальные данные складского учёта

            obj.stock_deducted = previous_order.stock_deducted
            obj.is_archived = previous_order.is_archived
            obj.is_hidden = previous_order.is_hidden

            # Защищаем завершённые и отменённые заказы

            if previous_order.status in ('cancelled', 'completed'):
                return

            # Возвращаем товары на склад при отмене

            if (
                obj.status == 'cancelled'
                and previous_order.stock_deducted
            ):

                order_items = OrderItem.objects.filter(
                    order=previous_order
                ).select_related('product').order_by('product_id')

                for item in order_items:

                    if item.product is not None:

                        Product.objects.filter(
                            pk=item.product.pk
                        ).update(
                            stock=F('stock') + item.quantity
                        )

                obj.stock_deducted = False

        super().save_model(request, obj, form, change)

    # Защита полей заказа

    def get_readonly_fields(self, request, obj=None):

        readonly_fields = super().get_readonly_fields(
            request, obj
        )

        if obj and obj.status in ('cancelled', 'completed'):

            return (
                *readonly_fields,
                'status',
                'customer_name',
                'phone',
                'delivery_method',
                'delivery_date',
                'delivery_time',
                'city',
                'street',
                'house',
                'apartment',
                'entrance',
                'floor',
                'delivery_comment',
                'payment_method',
            )

        return (
            *readonly_fields,
            'delivery_method',
        )

    # Права доступа

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):

        if not request.user.is_superuser:
            return False

        if obj and obj.status in ('cancelled', 'completed'):
            return False

        return True

    def has_delete_permission(self, request, obj=None):
        return False