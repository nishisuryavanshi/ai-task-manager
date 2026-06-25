# AI Task Manager

Full-stack Django web app with OpenAI integration for smart task management.

## Tech Stack
- **Backend**: Django 4.2, Django REST Framework, SimpleJWT
- **AI**: OpenAI GPT-3.5-turbo (auto-categorize, priority, deadline)
- **Database**: PostgreSQL (via psycopg2)
- **Frontend**: HTML, CSS, JavaScript (Fetch API)
- **Tests**: PyTest + pytest-django

## Features
- JWT authentication (register, login, refresh)
- Create tasks → AI auto-assigns category, priority, and suggested deadline
- Filter tasks by status, priority, search by title
- RESTful API: GET/POST/PATCH/DELETE `/api/tasks/`
- Dashboard stats (total, done, pending)
- Graceful fallback if OpenAI key not set

## Setup

### 1. Clone and install dependencies
```bash
git clone <your-repo>
cd ai_task_manager
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env — add your PostgreSQL credentials and OpenAI API key
```

### 3. Set up PostgreSQL
```sql
CREATE DATABASE ai_task_manager;
```

### 4. Run migrations
```bash
python manage.py migrate
python manage.py createsuperuser   # optional admin access
```

### 5. Start the development server
```bash
python manage.py runserver
```

Open http://127.0.0.1:8000 in your browser.

## Running Tests
```bash
pytest
```

All 20 tests should pass. The AI tests use the fallback logic (no real API call needed).

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/auth/register/` | Register new user |
| POST | `/api/auth/login/` | Login → get JWT tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| GET  | `/api/auth/me/` | Current user info |
| GET  | `/api/tasks/` | List tasks (filter: status, priority, search) |
| POST | `/api/tasks/` | Create task (AI enrichment) |
| GET  | `/api/tasks/<id>/` | Get single task |
| PATCH| `/api/tasks/<id>/` | Update task |
| DELETE| `/api/tasks/<id>/` | Delete task |
| POST | `/api/tasks/<id>/regenerate/` | Re-run AI on task |
| GET  | `/api/categories/` | List user categories |
| GET  | `/api/stats/` | Dashboard counts |

## Project Structure
```
ai_task_manager/
├── taskmanager/          # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── tasks/                # Main app
│   ├── models.py         # Task, Category models
│   ├── views.py          # All API views
│   ├── serializers.py    # DRF serializers
│   ├── urls.py           # App URL routes
│   ├── openai_service.py # Prompt engineering + fallback
│   └── admin.py
├── templates/            # HTML pages
│   ├── tasks/index.html
│   └── registration/login.html, register.html
├── static/
│   ├── css/style.css
│   └── js/api.js, app.js
├── tests/
│   └── test_tasks.py     # 20 PyTest unit tests
├── requirements.txt
├── .env.example
└── manage.py
```
