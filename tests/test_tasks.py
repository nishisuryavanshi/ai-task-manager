"""
PyTest unit tests for AI Task Manager
Covers: user registration, JWT auth, task CRUD, AI fallback, stats endpoint.
Run with:  pytest
"""
import pytest
from datetime import date
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

from tasks.models import Task, Category
from tasks.openai_service import _fallback_suggestions, get_ai_suggestions


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='nishi', email='nishi@test.com', password='testpass123'
    )


@pytest.fixture
def auth_client(client, user):
    """Returns an APIClient already authenticated with a JWT token."""
    response = client.post('/api/auth/login/', {
        'username': 'nishi',
        'password': 'testpass123',
    })
    token = response.data['access']
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    return client


@pytest.fixture
def sample_task(db, user):
    cat = Category.objects.create(name='Work', user=user)
    return Task.objects.create(
        user=user,
        title='Finish Django project',
        description='Build the task manager app.',
        category=cat,
        priority='high',
        status='todo',
        suggested_deadline=date.today(),
        ai_suggestion='High priority: project deadline is near.',
    )


# ─── Registration ─────────────────────────────────────────────────────────────

class TestRegistration:

    def test_register_new_user(self, client, db):
        response = client.post('/api/auth/register/', {
            'username': 'newuser',
            'email': 'new@test.com',
            'password': 'securepass99',
        })
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['user']['username'] == 'newuser'

    def test_register_duplicate_username(self, client, user):
        response = client.post('/api/auth/register/', {
            'username': 'nishi',
            'password': 'anotherpass',
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_weak_password(self, client, db):
        response = client.post('/api/auth/register/', {
            'username': 'weakuser',
            'password': '123',
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ─── JWT Auth ─────────────────────────────────────────────────────────────────

class TestJWTAuth:

    def test_login_returns_tokens(self, client, user):
        response = client.post('/api/auth/login/', {
            'username': 'nishi',
            'password': 'testpass123',
        })
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data

    def test_login_wrong_password(self, client, user):
        response = client.post('/api/auth/login/', {
            'username': 'nishi',
            'password': 'wrongpass',
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_me_requires_auth(self, client, db):
        response = client.get('/api/auth/me/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_me_returns_user_info(self, auth_client):
        response = auth_client.get('/api/auth/me/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == 'nishi'


# ─── Task CRUD ───────────────────────────────────────────────────────────────

class TestTaskCRUD:

    def test_create_task_with_ai_enrichment(self, auth_client, db):
        response = auth_client.post('/api/tasks/', {
            'title': 'Buy groceries',
            'description': 'Milk, eggs, bread',
        })
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'Buy groceries'
        # AI fallback must assign a priority
        assert response.data['priority'] in ('low', 'medium', 'high', 'urgent')
        # AI fallback must assign a category
        assert response.data['category_name'] is not None

    def test_list_tasks(self, auth_client, sample_task):
        response = auth_client.get('/api/tasks/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1

    def test_retrieve_single_task(self, auth_client, sample_task):
        response = auth_client.get(f'/api/tasks/{sample_task.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Finish Django project'

    def test_update_task_status(self, auth_client, sample_task):
        response = auth_client.patch(f'/api/tasks/{sample_task.id}/', {
            'status': 'done',
        })
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'done'

    def test_delete_task(self, auth_client, sample_task):
        response = auth_client.delete(f'/api/tasks/{sample_task.id}/')
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Task.objects.filter(id=sample_task.id).exists()

    def test_cannot_access_another_users_task(self, client, db, sample_task):
        other = User.objects.create_user(username='other', password='otherpass')
        resp = client.post('/api/auth/login/', {'username': 'other', 'password': 'otherpass'})
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        response = client.get(f'/api/tasks/{sample_task.id}/')
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_filter_by_status(self, auth_client, sample_task):
        response = auth_client.get('/api/tasks/?status=todo')
        assert response.status_code == status.HTTP_200_OK
        for task in response.data:
            assert task['status'] == 'todo'

    def test_filter_by_priority(self, auth_client, sample_task):
        response = auth_client.get('/api/tasks/?priority=high')
        assert response.status_code == status.HTTP_200_OK
        for task in response.data:
            assert task['priority'] == 'high'

    def test_search_by_title(self, auth_client, sample_task):
        response = auth_client.get('/api/tasks/?search=Django')
        assert response.status_code == status.HTTP_200_OK
        assert any('Django' in t['title'] for t in response.data)


# ─── AI Fallback Logic ────────────────────────────────────────────────────────

class TestAIFallback:

    def test_urgent_keyword_assigns_urgent_priority(self):
        result = _fallback_suggestions('URGENT: submit report now')
        assert result['priority'] == 'urgent'

    def test_meeting_keyword_assigns_high_priority(self):
        result = _fallback_suggestions('Team meeting tomorrow morning')
        assert result['priority'] == 'high'

    def test_study_keyword_assigns_low_priority(self):
        result = _fallback_suggestions('Study Python decorators')
        assert result['priority'] == 'low'
        assert result['category'] == 'Learning'

    def test_fallback_returns_all_required_keys(self):
        result = _fallback_suggestions('Random task')
        assert 'category' in result
        assert 'priority' in result
        assert 'suggested_deadline' in result
        assert 'ai_suggestion' in result

    def test_fallback_deadline_is_in_future(self):
        result = _fallback_suggestions('Do something')
        assert result['suggested_deadline'] >= date.today()

    def test_get_ai_suggestions_without_api_key(self, settings):
        settings.OPENAI_API_KEY = ''
        result = get_ai_suggestions('Buy medicine from pharmacy')
        assert result['priority'] in ('low', 'medium', 'high', 'urgent')


# ─── Stats Endpoint ───────────────────────────────────────────────────────────

class TestStats:

    def test_stats_returns_correct_counts(self, auth_client, user, db):
        cat = Category.objects.create(name='Work', user=user)
        Task.objects.create(user=user, title='T1', priority='urgent', status='todo', category=cat)
        Task.objects.create(user=user, title='T2', priority='high', status='in_progress', category=cat)
        Task.objects.create(user=user, title='T3', priority='medium', status='done', category=cat)

        response = auth_client.get('/api/stats/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['total'] == 3
        assert response.data['todo'] == 1
        assert response.data['in_progress'] == 1
        assert response.data['done'] == 1
        assert response.data['urgent'] == 1
        assert response.data['high'] == 1
