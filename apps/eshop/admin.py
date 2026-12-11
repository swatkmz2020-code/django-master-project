from django.contrib import admin

from eshop.models import Category, Comment, Product, Tag, Order, OrderItem


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'price',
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

    list_editable = ('stock',)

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
        'stock',
        'status',
    )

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


admin.site.register(Category)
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
        'total_price',
        'status',
        'created_at',
        'updated_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        '=id',
        'user__username',
        'user__email',
    )

    readonly_fields = (
        'order_number',
        'user',
        'total_price',
        'created_at',
        'updated_at',
    )

    fields = (
        'order_number',
        'user',
        'status',
        'total_price',
        'created_at',
        'updated_at',
    )

    list_editable = ('status',)

    list_per_page = 25

    ordering = ('-created_at',)

    date_hierarchy = 'created_at'

    inlines = [OrderItemInline]

    @admin.display(
        description='Номер заказа',
        ordering='id'
    )
    def order_number(self, obj):
        return obj.number

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False






