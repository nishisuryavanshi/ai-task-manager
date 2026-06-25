from django.contrib.auth.models import User
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Task, Category
from .serializers import (
    RegisterSerializer, UserSerializer,
    TaskSerializer, TaskCreateSerializer, CategorySerializer,
)
from .openai_service import get_ai_suggestions


# ─── Auth ────────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — create new user account."""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {'message': 'Account created successfully.', 'user': UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    """GET /api/auth/me/ — return currently logged-in user info."""
    return Response(UserSerializer(request.user).data)


# ─── Tasks ───────────────────────────────────────────────────────────────────

class TaskListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/tasks/       — list all tasks for the logged-in user
    POST /api/tasks/       — create a new task (AI enrichment fallback added)
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TaskCreateSerializer
        return TaskSerializer

    def get_queryset(self):
        qs = Task.objects.filter(user=self.request.user)

        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        # Filter by priority
        priority_filter = self.request.query_params.get('priority')
        if priority_filter:
            qs = qs.filter(priority=priority_filter)

        # Filter by category name
        category_filter = self.request.query_params.get('category')
        if category_filter:
            qs = qs.filter(category__name__iexact=category_filter)

        # Search by title
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(title__icontains=search)

        return qs

    def create(self, request, *args, **kwargs):
        serializer = TaskCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        title = serializer.validated_data['title']
        description = serializer.validated_data.get('description', '')

        try:
            # Try to call OpenAI to enrich the task
            ai_data = get_ai_suggestions(title, description)
        except Exception:
            # Fallback: If OpenAI fails or freezes, make default mock values
            ai_data = {
                'category': 'General',
                'priority': 'medium',
                'suggested_deadline': None,
                'ai_suggestion': 'AI features temporarily offline.'
            }

        # Get or create the category for this user
        category, _ = Category.objects.get_or_create(
            name=ai_data['category'],
            user=request.user,
        )

        task = Task.objects.create(
            user=request.user,
            title=title,
            description=description,
            category=category,
            priority=ai_data['priority'],
            suggested_deadline=ai_data['suggested_deadline'],
            ai_suggestion=ai_data['ai_suggestion'],
        )

        return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)


class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/tasks/<id>/ — retrieve single task
    PATCH  /api/tasks/<id>/ — partial update (e.g. mark done)
    DELETE /api/tasks/<id>/ — delete task
    """
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def regenerate_ai(request, pk):
    """POST /api/tasks/<id>/regenerate/ — re-run AI on an existing task."""
    try:
        task = Task.objects.get(pk=pk, user=request.user)
    except Task.DoesNotExist:
        return Response({'error': 'Task not found.'}, status=status.HTTP_404_NOT_FOUND)

    try:
        ai_data = get_ai_suggestions(task.title, task.description)
    except Exception:
        ai_data = {
            'category': 'General',
            'priority': 'medium',
            'suggested_deadline': None,
            'ai_suggestion': 'AI features temporarily offline.'
        }

    category, _ = Category.objects.get_or_create(
        name=ai_data['category'],
        user=request.user,
    )

    task.category = category
    task.priority = ai_data['priority']
    task.suggested_deadline = ai_data['suggested_deadline']
    task.ai_suggestion = ai_data['ai_suggestion']
    task.save()

    return Response(TaskSerializer(task).data)


# ─── Categories ──────────────────────────────────────────────────────────────

class CategoryListView(generics.ListAPIView):
    """GET /api/categories/ — list all categories for the logged-in user."""
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)


# ─── Dashboard stats ─────────────────────────────────────────────────────────

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def stats(request):
    """GET /api/stats/ — return task counts grouped by status and priority."""
    tasks = Task.objects.filter(user=request.user)
    return Response({
        'total': tasks.count(),
        'todo': tasks.filter(status='todo').count(),
        'in_progress': tasks.filter(status='in_progress').count(),
        'done': tasks.filter(status='done').count(),
        'urgent': tasks.filter(priority='urgent').count(),
        'high': tasks.filter(priority='high').count(),
    })