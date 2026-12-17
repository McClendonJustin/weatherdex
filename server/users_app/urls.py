from django.urls import path

from .views import Register, LogIn, LogOut, Me

urlpatterns = [
    path('auth/register/', Register.as_view(), name='register'),
    # Was named 'logout' by mistake, which clashed with the real logout route just below.
    path('auth/login/', LogIn.as_view(), name='login'),
    path('auth/logout/', LogOut.as_view(), name='logout'),
    path('auth/me/', Me.as_view(), name='me'),
]
