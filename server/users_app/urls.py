from django.urls import path

from .views import Register, LogIn, LogOut, Me

urlpatterns = [
    path('auth/register/', Register.as_view(), name='register'),
    path('auth/login/', LogIn.as_view(), name='logout'),
    path('auth/logout/', LogOut.as_view(), name='logout'),
    path('auth/me/', Me.as_view(), name='me'),
]
