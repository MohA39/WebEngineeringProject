from django.urls import path

from . import views

urlpatterns = [
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('check-username/', views.check_username, name='check_username'),   # Ajax
    # Super Admin
    path('users/', views.manage_users, name='manage_users'),
    path('users/add-admin/', views.user_add_admin, name='user_add_admin'),
    path('users/<int:pk>/role/', views.user_role, name='user_role'),
    path('users/<int:pk>/status/', views.user_status, name='user_status'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
]
