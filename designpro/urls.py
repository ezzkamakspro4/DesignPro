from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from studio import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("cabinet/", views.cabinet, name="cabinet"),
    path("cabinet/new/", views.create, name="create"),
    path("cabinet/<int:pk>/delete/", views.remove, name="remove"),
    path("superadmin", views.dashboard, name="dashboard"),
    path("superadmin/<int:pk>/decision/", views.decide, name="decide"),
    path("superadmin/categories/", views.categories, name="categories"),
    path("superadmin/categories/<int:pk>/delete/", views.delete_category, name="delete_category"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

