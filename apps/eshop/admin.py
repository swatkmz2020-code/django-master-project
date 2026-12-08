from django.contrib import admin

from eshop.models import Category, Comment, Product, Tag


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'price',
        'status',
        'author',
        'created_at',
    )

    list_filter = ('status', 'category', 'country')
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
        'status',
    )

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





