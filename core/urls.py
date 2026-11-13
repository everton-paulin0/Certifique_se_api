from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('certificates.urls')),  # Inclui as rotas do app certificates com o prefixo /api/
]
