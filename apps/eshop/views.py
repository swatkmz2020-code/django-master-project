from .forms import CheckoutForm
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Q
from django.db.models import Count, Exists, OuterRef, Value, BooleanField
from django.db import transaction
from django.utils import timezone
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView
)
from eshop.forms import ProductForm
from eshop.models import (
    Cart,
    CartItem,
    Category,
    Comment,
    Order,
    OrderItem,
    Product,
    Tag,
)
from django.db.models import BooleanField, Exists, OuterRef, Subquery, IntegerField, Value, F
from django.db.models.functions import Coalesce



def get_product_cards_queryset(user):

    # Подсчёт комментариев

    comments_subquery = (
        Comment.objects.filter(product=OuterRef("pk"))
        .values("product")
        .annotate(cnt=Count("id"))
        .values("cnt")
    )

    # Подсчёт избранного

    favorites_subquery = (
        Product.favorited_by_users.through.objects.filter(
            product_id=OuterRef("pk")
        )
        .values("product_id")
        .annotate(cnt=Count("id"))
        .values("cnt")
    )

    queryset = (
        Product.objects.filter(status="published")
        .select_related("category", "author")
        .prefetch_related("tags")
        .defer("text")
        .annotate(
            comments_count=Coalesce(
                Subquery(
                    comments_subquery,
                    output_field=IntegerField()
                ),
                0
            ),
            favorites_count=Coalesce(
                Subquery(
                    favorites_subquery,
                    output_field=IntegerField()
                ),
                0
            ),
        )
    )

    if user.is_authenticated:

        user_favorites = Product.objects.filter(
            pk=OuterRef("pk"),
            favorited_by_users=user,
        )

        queryset = queryset.annotate(
            is_favorited=Exists(user_favorites)
        )

    else:

        queryset = queryset.annotate(
            is_favorited=Value(
                False,
                output_field=BooleanField()
            )
        )

    return queryset

class HomePageView(TemplateView):
    template_name = 'eshop/pages/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        products_queryset = get_product_cards_queryset(
            self.request.user
        )

        # Товары в наличии

        available_products = products_queryset.filter(
            stock__gt=0
        )

        # Акции и скидки

        context['sale_products'] = available_products.filter(
            sale_price__isnull=False,
            sale_price__gt=0,
            sale_price__lt=F('price')
        ).order_by('-created_at')[:5]

        # Популярные товары

        context['popular_products'] = available_products.order_by(
            '-views',
            '-favorites_count',
            '-created_at'
        )[:5]

        # Новинки

        context['new_products'] = available_products.order_by(
            '-created_at'
        )[:5]

        return context



class ProductListView(ListView):

    context_object_name = 'products'
    template_name = 'eshop/pages/product_list.html'
    products_per_batch = 24

    def get_queryset(self):

        self.show_all_products = (
            self.request.GET.get('all') == '1'
        )

        self.products_queryset = get_product_cards_queryset(
            self.request.user
        )

        if not self.show_all_products:
            return self.products_queryset.none()

        return self.products_queryset[:self.products_per_batch]

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        batch_size = self.products_per_batch

        context['has_more_products'] = (
            self.show_all_products
            and self.products_queryset[
                batch_size:batch_size + 1
            ].exists()
        )

        context['products_per_batch'] = batch_size

        # Получаем категории товаров

        categories = Category.objects.all().order_by('name')

        context['categories'] = categories
        context['active_category'] = None
        context['show_all_products'] = self.show_all_products

        # Подбираем фотографию для каждой категории

        category_cards = []

        if not self.show_all_products:

            for category in categories:

                product = Product.objects.filter(
                    category=category,
                    status='published'
                ).exclude(
                    image__isnull=True
                ).exclude(
                    image=''
                ).order_by('pk').first()

                category_cards.append({
                    'category': category,
                    'product': product
                })

        context['category_cards'] = category_cards

        return context

def load_more_products_view(request):

    try:
        offset = max(int(request.GET.get('offset', 0)), 0)

    except (ValueError, TypeError):
        return JsonResponse(
            {'error': 'Некорректный offset'},
            status=400
        )

    batch_size = ProductListView.products_per_batch

    products_queryset = get_product_cards_queryset(
        request.user
    )

    products = products_queryset[
        offset:offset + batch_size
    ]

    products_html = ''.join(
        render_to_string(
            'eshop/includes/product_container.html',
            {'product': product},
            request
        )
        for product in products
    )

    has_more_products = products_queryset[
        offset + batch_size:offset + batch_size + 1
    ].exists()

    return JsonResponse({
        'html': products_html,
        'has_more': has_more_products
    })

class CategoryProductsView(ListView):

    context_object_name = 'products'
    template_name = 'eshop/pages/category_products.html'

    def get_queryset(self):

        self.category = get_object_or_404(
            Category,
            slug=self.kwargs['category_slug']
        )

        return get_product_cards_queryset(
            self.request.user
        ).filter(
            category=self.category
        )

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        context['category'] = self.category

        context['categories'] = Category.objects.all().order_by(
            'name'
        )

        context['active_category'] = self.category

        return context

class TagProductsView(ListView):
    context_object_name = 'products'
    template_name = 'eshop/pages/tag_products.html'

    def get_queryset(self):
        self.tag = get_object_or_404(Tag, slug=self.kwargs['tag_slug'])
        return Product.objects.filter(tags=self.tag, status='published')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tag'] = self.tag
        return context


class CountryProductsView(ListView):
    context_object_name = 'products'
    template_name = 'eshop/pages/country_products.html'

    def get_queryset(self):
        self.country = self.kwargs['country']
        return Product.objects.filter(
            country__iexact=self.country,
            status='published'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['country'] = self.country
        return context


class ProductsSearchView(ListView):
    template_name = "eshop/pages/products_search.html"
    context_object_name = 'products'
    paginate_by = 3

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_performed'] = any(self.request.GET.keys())
        return context

    def get_queryset(self):
        search_query = self.request.GET.get("q")
        if search_query:
            queryset = Product.objects.filter(status="published")
            condition = Q(title__icontains=search_query) | Q(text__icontains=search_query)
            search_in_categories = self.request.GET.get("in_categories") == 'on'
            search_in_tags = self.request.GET.get("in_tags") == 'on'
            if search_in_categories:
                condition |= Q(category__name__icontains=search_query)
            if search_in_tags:
                condition |= Q(tags__name__icontains=search_query)
            return queryset.filter(condition).distinct()
        return Product.objects.none()


class ProductDetailView(DetailView):
    slug_url_kwarg = 'product_slug'
    template_name = 'eshop/pages/product_detail.html'
    comments_per_batch = 5

    def get_queryset(self):
        base_queryset = Product.objects.select_related('category', 'author').prefetch_related(
            'tags', 'liked_by_users', 'disliked_by_users'
        )
        if self.request.user.is_authenticated:
            return base_queryset.filter(
                Q(status="published") | Q(author=self.request.user)
            )
        return base_queryset.filter(status="published")

    def get_object(self, queryset=None):
        product: Product = super().get_object(queryset)  # type: ignore

        user = self.request.user
        session_key = f'product_{product.slug}_viewed'
        
        if not self.request.session.get(session_key, False) and product.author != user:
            Product.objects.filter(pk=product.pk).update(views=F("views") + 1)  # type: ignore
            product.views += 1
            self.request.session[session_key] = True

        if user.is_authenticated and user != product.author:
            product.viewed_by_users.add(user)

        return product

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        user = self.request.user
        product = self.object  # type: ignore
        
        context['is_liked'] = False
        context['is_disliked'] = False
        
        if user.is_authenticated:
            context['is_liked'] = product.liked_by_users.filter(pk=user.pk).exists()
            context['is_disliked'] = product.disliked_by_users.filter(pk=user.pk).exists()
            
        context['likes_count'] = product.liked_by_users.count()
        context['dislikes_count'] = product.disliked_by_users.count()

        # Берем только корневые комментарии (без родителей)
        comments_queryset = product.comments.filter(parent__isnull=True)
        context["comments"] = comments_queryset[:self.comments_per_batch]
        context["has_more_comments"] = comments_queryset.count() > self.comments_per_batch
        context["comments_per_batch"] = self.comments_per_batch

        return context


class ProductAddView(LoginRequiredMixin, CreateView):

    def dispatch(self, request, *args, **kwargs):
        return HttpResponseForbidden(
            "Добавление товаров доступно только через админку."
        )
    
    form_class = ProductForm
    extra_context = {
        "title": "Добавить товар",
        "h1": "Новый товар",
        "submit_button_text": "Добавить"
    }
    template_name = 'eshop/pages/product_form.html'

    def form_valid(self, form):
        product = form.save(commit=False)
        product.author = self.request.user
        product.save()
                
        tag_names = form.cleaned_data.get('tags_input') or []
                
        for tag_name in tag_names:
            tag, _ = Tag.objects.get_or_create(name=tag_name)
            product.tags.add(tag)

        messages.success(self.request, 'Товар успешно добавлен!')       
        return redirect('eshop:product_detail', product_slug=product.slug)


class ProductEditView(LoginRequiredMixin, UpdateView):
    model = Product
    slug_url_kwarg = 'product_slug'
    form_class = ProductForm
    template_name = 'eshop/pages/product_form.html'

    def dispatch(self, request, *args, **kwargs):
        return HttpResponseForbidden(
            "Редактирование товаров доступно только через админку."
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        context['title'] = "Редактировать товар"
        context['h1'] = "Редактирование"
        context['submit_button_text'] = "Сохранить"
        
        context['form'].fields['tags_input'].initial = ", ".join(tag.name for tag in self.object.tags.all())  # type: ignore
        
        return context

    def form_valid(self, form):
        product = form.save()
        product.tags.clear()
        
        raw_tags = form.cleaned_data.get('tags_input') or ''
        
        if isinstance(raw_tags, str):
            tag_names = [t.strip() for t in raw_tags.split(',') if t.strip()]
        else:
            tag_names = raw_tags
            
        for tag_name in tag_names:
            name = tag_name.name if hasattr(tag_name, 'name') else str(tag_name).strip()  # type: ignore
            if name:
                tag, _ = Tag.objects.get_or_create(name=name)
                product.tags.add(tag)
            
        return redirect('eshop:product_detail', product_slug=product.slug)


class ProductRemoveView(LoginRequiredMixin, DeleteView):
    model = Product
    slug_url_kwarg = 'product_slug'
    template_name = 'eshop/pages/product_remove_confirm.html'
    success_url = reverse_lazy('eshop:product_list')

    def dispatch(self, request, *args, **kwargs):
        return HttpResponseForbidden(
            "Удаление товаров доступно только через админку."
        )


@require_POST
def product_like(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    product = get_object_or_404(Product, pk=pk)
    user = request.user

    if product.author == user:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    if product.liked_by_users.filter(pk=user.pk).exists():
        product.liked_by_users.remove(user)
        has_liked = False
    else:
        product.liked_by_users.add(user)
        product.disliked_by_users.remove(user)
        has_liked = True

    return JsonResponse({
        'likes_count': product.liked_by_users.count(),
        'dislikes_count': product.disliked_by_users.count(),
        'has_liked': has_liked,
        'has_disliked': product.disliked_by_users.filter(pk=user.pk).exists(),
    })


@require_POST
def product_dislike(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    product = get_object_or_404(Product, pk=pk)
    user = request.user

    if product.author == user:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    if product.disliked_by_users.filter(pk=user.pk).exists():
        product.disliked_by_users.remove(user)
        has_disliked = False
    else:
        product.disliked_by_users.add(user)
        product.liked_by_users.remove(user)
        has_disliked = True

    return JsonResponse({
        'likes_count': product.liked_by_users.count(),
        'dislikes_count': product.disliked_by_users.count(),
        'has_liked': product.liked_by_users.filter(pk=user.pk).exists(),
        'has_disliked': has_disliked,
    })


def product_favorite_toggle_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if request.user in product.favorited_by_users.all():
        product.favorited_by_users.remove(request.user)
        is_favorite = False
    else:
        product.favorited_by_users.add(request.user)
        is_favorite = True

    return JsonResponse({
        'status': 'success',
        'is_favorite': is_favorite,
        'favorites_count': product.favorited_by_users.count()
    })


@require_POST
def add_comment_view(request, product_id):
    text = request.POST.get('text').strip()
    if not text:
        return JsonResponse({'success': False, 'error': 'Текст комментария не может быть пустым'})

    product = get_object_or_404(Product, id=product_id)
    parent_id = request.POST.get('parent_id')
    comment_data = {
        'product': product,
        'author': request.user,
        'text': text
    }
    if parent_id is not None:
        comment_data['parent'] = Comment.objects.get(id=parent_id)
    comment = Comment.objects.create(**comment_data)

    comment_html = render_to_string(
        "eshop/includes/comment_container.html",
        {"comment": comment},
        request
    )

    return JsonResponse({
        'success': True,
        'comment_html': comment_html,
        'comments_count': product.comments.count()  # type: ignore

    })



def load_more_comments_view(request, product_id):
    from time import sleep
    sleep(0.5)

    offset = int(request.GET.get("offset"))
    product = get_object_or_404(Product, id=product_id)
    # Берем только корневые комментарии (без родителей)
    comments_queryset = product.comments.filter(parent__isnull=True)  # type: ignore
    comments = comments_queryset[offset:offset + ProductDetailView.comments_per_batch]

    comments_html = ''.join(
        [
            render_to_string("eshop/includes/comment_container.html", {"comment": comment}, request)
            for comment in comments
        ]
    )
    has_more_comments = offset + ProductDetailView.comments_per_batch < comments_queryset.count()

    return JsonResponse({
        'html': comments_html,
        'has_more': has_more_comments
    })

@login_required
@require_POST
def add_to_cart_view(request, product_id):

    with transaction.atomic():

        cart, _ = Cart.objects.get_or_create(
            user=request.user
        )

        cart = Cart.objects.select_for_update().get(
            pk=cart.pk
        )

        product = get_object_or_404(
            Product,
            id=product_id,
            status='published'
        )

        cart_item = CartItem.objects.filter(
            cart=cart,
            product=product
        ).first()

        current_quantity = (
            cart_item.quantity if cart_item else 0
        )

        # Проверяем складской остаток
        if current_quantity >= product.stock:
            return JsonResponse({
                'success': False,
                'cart_count': cart.total_items,
                'item_quantity': current_quantity,
                'message': (
                    f'Недостаточно товара «{product.title}». '
                    f'На складе: {product.stock} шт.'
                )
            }, status=400)

        # Добавляем товар в корзину
        if cart_item:
            cart_item.quantity += 1
            cart_item.save(update_fields=['quantity'])
        else:
            cart_item = CartItem.objects.create(
                cart=cart,
                product=product,
                quantity=1
            )

        return JsonResponse({
            'success': True,
            'cart_count': cart.total_items,
            'item_quantity': cart_item.quantity,
            'message': (
                f'Товар «{product.title}» добавлен в корзину'
            )
        })


class CartDetailView(LoginRequiredMixin, DetailView):
    model = Cart
    template_name = 'eshop/pages/cart_detail.html'
    context_object_name = 'cart'

    def get_object(self, queryset=None):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return cart

    
@login_required
@require_POST
def cart_remove(request, product_id):
    # Находим элемент корзины текущего пользователя по id товара и удаляем его
    cart_item = get_object_or_404(CartItem, user=request.user, product_id=product_id)
    cart_item.delete()
    return redirect('cart_detail') # укажите имя вашего маршрута страницы корзины


def get_cart_json_response(cart, item=None):
    return JsonResponse({
        'success': True,
        'item_quantity': item.quantity if item else 0,
        'item_total_price': f"{item.total_price:.2f}".replace('.', ',') if item else "0,00",
        'cart_total_price': f"{cart.total_price:.2f}".replace('.', ','),
        'cart_count': cart.total_items,
    })

@login_required
@require_POST
def cart_increase_view(request, product_id):

    with transaction.atomic():

        product = get_object_or_404(
            Product,
            id=product_id,
            status='published'
        )

        cart, _ = Cart.objects.get_or_create(
            user=request.user
        )

        cart = Cart.objects.select_for_update().get(pk=cart.pk)

        cart_item = CartItem.objects.filter(
            cart=cart,
            product=product
        ).first()

        current_quantity = cart_item.quantity if cart_item else 0

        # Проверяем доступное количество
        if current_quantity >= product.stock:
            return JsonResponse({
                'success': False,
                'cart_count': cart.total_items,
                'item_quantity': current_quantity,
                'message': (
                    f'Достигнут максимальный остаток. '
                    f'На складе: {product.stock} шт.'
                )
            }, status=400)

        if cart_item:
            cart_item.quantity += 1
            cart_item.save(update_fields=['quantity'])
        else:
            cart_item = CartItem.objects.create(
                cart=cart,
                product=product,
                quantity=1
            )

        return get_cart_json_response(cart, cart_item)

@login_required
def cart_decrease_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart_item = get_object_or_404(CartItem, cart__user=request.user, product=product)
    cart = cart_item.cart
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
        return get_cart_json_response(cart, cart_item)
    else:
        cart_item.delete()
        return get_cart_json_response(cart, None)

@login_required
def cart_remove_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = get_object_or_404(Cart, user=request.user)
    CartItem.objects.filter(cart=cart, product=product).delete()
    return get_cart_json_response(cart, None)

# Оформление заказа и доставки

@login_required
def checkout(request):

    cart = Cart.objects.filter(
        user=request.user
    ).first()

    if not cart or not CartItem.objects.filter(cart=cart).exists():
        messages.warning(
            request,
            'Ваша корзина пуста.'
        )
        return redirect('eshop:cart_detail')

    if request.method == 'POST':

        form = CheckoutForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                cart = Cart.objects.select_for_update().filter(
                    user=request.user
                ).first()

                if not cart:
                    messages.warning(
                        request,
                        'Ваша корзина пуста.'
                    )
                    return redirect('eshop:cart_detail')

                cart_items = list(
                    CartItem.objects.select_for_update()
                    .filter(cart=cart)
                    .select_related('product')
                )

                if not cart_items:
                    messages.warning(
                        request,
                        'Ваша корзина пуста.'
                    )
                    return redirect('eshop:cart_detail')

                products = {
                    product.pk: product
                    for product in Product.objects.select_for_update()
                    .filter(
                        pk__in=[
                            item.product.pk
                            for item in cart_items
                        ]
                    )
                    .order_by('pk')
                }

                # Проверяем наличие товаров

                for item in cart_items:

                    product = products[item.product.pk]

                    if (
                        product.status != 'published'
                        or item.quantity < 1
                        or product.final_price < 0
                    ):
                        messages.error(
                            request,
                            f'Товар «{product.title}» недоступен для заказа.'
                        )
                        return redirect('eshop:cart_detail')

                    if item.quantity > product.stock:

                        messages.error(
                            request,
                            f'Недостаточно товара «{product.title}». '
                            f'На складе: {product.stock} шт., '
                            f'в корзине: {item.quantity} шт.'
                        )

                        return redirect('eshop:cart_detail')

                # Рассчитываем стоимость товаров

                total_price = sum(
                    products[item.product.pk].final_price * item.quantity
                    for item in cart_items
                )

                # Рассчитываем стоимость доставки

                if form.cleaned_data['delivery_method'] == 'courier':
                    delivery_cost = Decimal('150.00')
                else:
                    delivery_cost = Decimal('0.00')

                # Создаём заказ

                order = form.save(commit=False)

                order.user = request.user
                order.status = 'new'
                order.total_price = total_price
                order.delivery_cost = delivery_cost
                order.stock_deducted = True

                order.save()

                # Сохраняем позиции заказа

                OrderItem.objects.bulk_create([
                    OrderItem(
                        order=order,
                        product=products[item.product.pk],
                        product_title=products[item.product.pk].title,
                        price=products[item.product.pk].final_price,
                        quantity=item.quantity
                    )
                    for item in cart_items
                ])

                # Списываем товары со склада

                for item in cart_items:

                    Product.objects.filter(
                        pk=item.product.pk
                    ).update(
                        stock=F('stock') - item.quantity
                    )

                # Очищаем корзину

                CartItem.objects.filter(
                    cart=cart,
                    pk__in=[
                        item.pk for item in cart_items
                    ]
                ).delete()

                messages.success(
                    request,
                    f'Заказ №{order.number} успешно оформлен!'
                )

            return redirect('users:my_orders')

    else:

        form = CheckoutForm(
            initial={
                'customer_name': (
                    request.user.get_full_name()
                    or request.user.username
                ),
                'delivery_method': 'courier',
                'payment_method': 'card',
            }
        )

    # Подготавливаем данные страницы оформления

    cart_items = CartItem.objects.filter(
        cart=cart
    ).select_related('product')

    total_price = sum(
        (
            item.product.final_price * item.quantity
            for item in cart_items
        ),
        Decimal('0.00')
    )

    context = {
        'form': form,
        'cart': cart,
        'cart_items': cart_items,
        'total_price': total_price,
        'courier_cost': Decimal('150.00'),
    }

    return render(
        request,
        'eshop/pages/checkout.html',
        context
    )

# Подтверждение заказа покупателем

@login_required
@require_POST
def confirm_order(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        user=request.user
    )

    updated = Order.objects.filter(
        pk=order.pk,
        status='new'
    ).update(
        status='confirmed',
        updated_at=timezone.now()
    )

    if updated:
        messages.success(
            request,
            f'Заказ №{order.number} успешно подтверждён!'
        )
    else:
        messages.warning(
            request,
            'Этот заказ нельзя подтвердить.'
        )

    return redirect('users:my_orders')

# Отмена заказа покупателем

@login_required
@require_POST
def cancel_order(request, order_id):

    with transaction.atomic():

        # Блокируем заказ на время отмены
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=order_id,
            user=request.user
        )

        # Проверяем возможность отмены
        if order.status not in ('new', 'confirmed'):
            messages.warning(
                request,
                'Этот заказ нельзя отменить.'
            )
            return redirect('users:my_orders')

        # Возвращаем товары на склад
        if order.stock_deducted:

            order_items = OrderItem.objects.filter(
                order=order
            ).select_related(
                'product'
            ).order_by('product_id')

            for item in order_items:

                if item.product is not None:
                    Product.objects.filter(
                        pk=item.product.pk
                    ).update(
                        stock=F('stock') + item.quantity
                    )

            order.stock_deducted = False

        # Изменяем статус заказа
        order.status = 'cancelled'

        order.save(
            update_fields=[
                'status',
                'stock_deducted',
                'updated_at'
            ]
        )

        messages.success(
            request,
            f'Заказ №{order.number} отменён.'
        )

    return redirect('users:my_orders')

# Перенос заказа в историю

@login_required
@require_POST
def archive_order(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        user=request.user
    )

    updated = Order.objects.filter(
        pk=order.pk,
        status__in=['confirmed', 'completed', 'cancelled'],
        is_hidden=False,
        is_archived=False
    ).update(
        is_archived=True
    )

    if updated:
        messages.success(
            request,
            f'Заказ №{order.number} перенесён в историю.'
        )
    else:
        messages.warning(
            request,
            'Этот заказ нельзя перенести в историю.'
        )

    return redirect('users:my_orders')

# Скрытие заказа из истории покупателя

@login_required
@require_POST
def hide_order(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        user=request.user
    )

    updated = Order.objects.filter(
        pk=order.pk,
        status__in=['completed', 'cancelled'],
        is_hidden=False
    ).update(
        is_hidden=True
    )

    if updated:
        messages.success(
            request,
            f'Заказ №{order.number} скрыт из истории.'
        )
    else:
        messages.warning(
            request,
            'Этот заказ пока нельзя скрыть.'
        )

    return redirect('/users/my-orders/?tab=history')

# Очистка истории заказов покупателя

# Очистка всей истории заказов

@login_required
@require_POST
def clear_order_history(request):

    Order.objects.filter(
        user=request.user,
        is_hidden=False
    ).filter(
        Q(is_archived=True)
        | Q(status__in=['completed', 'cancelled'])
    ).update(
        is_hidden=True
    )

    return redirect('/users/my-orders/?tab=history')