from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/me/', views.me, name='me'),

    # Tasks
    path('tasks/', views.TaskListCreateView.as_view(), name='task-list-create'),
    path('tasks/<int:pk>/', views.TaskDetailView.as_view(), name='task-detail'),
    path('tasks/<int:pk>/regenerate/', views.regenerate_ai, name='task-regenerate'),

    # Categories
    path('categories/', views.CategoryListView.as_view(), name='category-list'),

    # Dashboard stats
    path('stats/', views.stats, name='stats'),
]
