from django.contrib.auth.mixins import LoginRequiredMixin
from eshop.models import Order
from django.db.models import Q
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView as AuthLoginView, LogoutView as AuthLogoutView, PasswordChangeView
from .forms import ProfileUpdateForm
from django.urls import reverse_lazy
from django.views.generic import UpdateView
from django.views.generic import CreateView, DetailView, ListView, TemplateView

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
class ProfileView(LoginRequiredMixin, DetailView):
    model = User
    slug_url_kwarg = 'username'
    slug_field = 'username'
    template_name = 'users/pages/profile.html'
    context_object_name = 'user'

    def get_queryset(self):
        return User.objects.filter(pk=self.request.user.pk)


class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'users/pages/password_change.html'
    success_url = reverse_lazy('users:password_change_done')

    def form_valid(self, form):
        messages.success(self.request, 'Пароль успешно изменен!')
        return super().form_valid(form)


class PasswordChangeDoneView(TemplateView):
    template_name = 'users/pages/password_change_done.html'


@method_decorator(never_cache, name='dispatch')
class SettingsView(LoginRequiredMixin, UpdateView):
    """Редактирование настроек личного кабинета."""

    model = User
    form_class = ProfileUpdateForm
    template_name = 'users/pages/settings.html'
    context_object_name = 'user'
    success_url = reverse_lazy('users:settings')

    def get_object(self, queryset=None):
        return self.request.user


class MyOrdersView(LoginRequiredMixin, ListView):
    """Активные заказы и история покупок."""

    template_name = 'users/pages/my_orders.html'
    context_object_name = 'orders'
    paginate_by = 10

    def get_active_orders(self):

        return Order.objects.filter(
            user=self.request.user,
            is_archived=False,
            is_hidden=False,
            status__in=[
                'new',
                'confirmed',
                'processing',
                'ready',
                'delivering'
            ]
        )

    def get_history_orders(self):

        return Order.objects.filter(
            user=self.request.user,
            is_hidden=False
        ).filter(
            Q(is_archived=True)
            | Q(status__in=['completed', 'cancelled'])
        )

    def get_queryset(self):

        tab = self.request.GET.get('tab', 'active')

        if tab == 'history':
            queryset = self.get_history_orders()
        else:
            queryset = self.get_active_orders()

        return queryset.prefetch_related(
            'items'
        ).order_by('-created_at')

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        tab = self.request.GET.get('tab', 'active')

        context['active_tab'] = (
            'history' if tab == 'history' else 'active'
        )

        context['active_count'] = (
            self.get_active_orders().count()
        )

        context['history_count'] = (
            self.get_history_orders().count()
        )

        return context



