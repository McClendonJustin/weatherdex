"""
URL configuration for task_api project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # The account routes (auth/register, auth/login, auth/logout, auth/me) now live under /api/v1/
    # like every other resource, so the whole API shares one version prefix.
    path("api/v1/", include("users_app.urls")),
    path("api/v1/pokemon/", include("pokemon_app.urls")),
    path("api/v1/roster/", include("roster_app.urls")),
    path("api/v1/teams/", include("teams_app.urls")),
    path("api/v1/expeditions/", include("expeditions_app.urls")),
]
