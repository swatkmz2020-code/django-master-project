from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name="login"),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path("favorite-products/", views.FavoriteProductsView.as_view(), name="favorite_products"),
    path('password-change/', views.CustomPasswordChangeView.as_view(), name='password_change'),
    path('password-change/done/', views.PasswordChangeDoneView.as_view(), name='password_change_done'),
    path('settings/', views.SettingsView.as_view(), name='settings'),
    path('my-orders/', views.MyOrdersView.as_view(), name='my_orders'),
    path("<str:username>/", views.ProfileView.as_view(), name='profile'),
]