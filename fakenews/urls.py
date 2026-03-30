from django.contrib import admin
from django.urls import path
from detector import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home),
    path('history/', views.history),
    path('dashboard/', views.dashboard),
]