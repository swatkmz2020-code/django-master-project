from django.contrib.auth.mixins import LoginRequiredMixin
from eshop.models import Order
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView as AuthLoginView, LogoutView as AuthLogoutView, PasswordChangeView
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, TemplateView
from django.views.generic.list import MultipleObjectMixin

from users.forms import CustomAuthenticationForm, RegisterForm
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache


User = get_user_model()


class RegisterView(CreateView):
    template_name = 'users/pages/register.html'
    form_class = RegisterForm
    success_url = reverse_lazy('users:login')


class LoginView(AuthLoginView):
    template_name = 'users/pages/login.html'
    authentication_form = CustomAuthenticationForm

    def get_success_url(self):
        next_url = self.request.GET.get('next', settings.DEFAULT_LOGIN_REDIRECT_URL)

        if next_url == settings.DEFAULT_LOGIN_REDIRECT_URL:
            return reverse_lazy(next_url, kwargs={'username': self.request.user.username})

        return next_url

    def form_invalid(self, form):
        messages.warning(self.request, 'Ошибка входа!')
        return super().form_invalid(form)



class LogoutView(AuthLogoutView):
    next_page = reverse_lazy('eshop:home_page')


class FavoriteProductsView(ListView):
    template_name = 'users/pages/favorite_products.html'
    context_object_name = "products"
    paginate_by = 24

    def get_queryset(self):
        return self.request.user.favorited_products.all() # type: ignore


@method_decorator(never_cache, name='dispatch')
class ProfileView(DetailView, MultipleObjectMixin):
    model = User
    slug_url_kwarg = 'username'
    slug_field = 'username'
    template_name = 'users/pages/profile.html'
    # context_object_name = 'user' # Необязательно
    paginate_by = 4

    def get_context_data(self, **kwargs):
        products = self.object.products.all()  # type: ignore
        
        # Заполняем queryset, чтобы django было что пагинировать
        context = super().get_context_data(object_list=products, **kwargs)
        
        context['products'] = context['object_list']
        del context['object_list']
        
        return context


class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'users/pages/password_change.html'
    success_url = reverse_lazy('users:password_change_done')

    def form_valid(self, form):
        messages.success(self.request, 'Пароль успешно изменен!')
        return super().form_valid(form)


class PasswordChangeDoneView(TemplateView):
    template_name = 'users/pages/password_change_done.html'


class SettingsView(TemplateView):
    """Страница настроек профиля"""
    template_name = 'users/pages/settings.html'


class MyOrdersView(LoginRequiredMixin, ListView):
    """История заказов покупателя."""

    template_name = 'users/pages/my_orders.html'
    context_object_name = 'orders'
    paginate_by = 10

    def get_queryset(self):
        return (
            Order.objects
            .filter(user=self.request.user)
            .prefetch_related('items')
            .order_by('-created_at')
        )



