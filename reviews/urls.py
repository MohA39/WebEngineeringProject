from django.urls import path

from . import views

urlpatterns = [
    path('write/', views.review_submit, name='review_submit'),
    path('mine/', views.my_reviews, name='my_reviews'),
    path('<int:pk>/edit/', views.review_edit, name='review_edit'),
    path('<int:pk>/delete/', views.review_delete, name='review_delete'),
    path('queue/', views.review_queue, name='review_queue'),
    path('<int:pk>/approve/', views.review_approve, name='review_approve'),
    path('<int:pk>/reject/', views.review_reject, name='review_reject'),
]
