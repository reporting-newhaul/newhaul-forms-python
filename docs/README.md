# Dual-Mode Form Builder & Publisher

[![Django](https://img.shields.io/badge/Django-5.0+-green.svg)](https://djangoproject.com)
[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-Proprietary-red.svg)](LICENSE)

A production-ready, enterprise-grade form builder and response platform supporting traditional, conversational (Typeform-style), and hybrid form modes. Built with Django, TailwindCSS, and deployed via Docker.

---

## ✨ Features

### Form Modes
- **Traditional Forms** — Multi-field, multi-page layouts with columns
- **Conversational Forms** — One-question-at-a-time Typeform-style experience
- **Hybrid Forms** — Mix both modes in a single form by section

### Form Builder
- 🎨 **Drag-and-Drop Builder** — Visual form creation with SortableJS
- ↩️ **Undo/Redo** — Full version history support
- 🎭 **Theme Editor** — Colors, fonts, backgrounds, presets
- 👁️ **Live Preview** — Real-time traditional & conversational preview
- 📋 **18 Question Types** — Text, email, dropdowns, file upload, signature, geolocation, matrix, and more
- 🏷️ **Default Values** — Pre-fill fields with static text or dynamic merge tags ({today}, {user:email}, etc.)

### Dynamic Data
- 🗄️ **Database Sources** — Populate dropdowns from MySQL tables
- 🌐 **API Sources** — Fetch options from REST APIs with authentication
- 🔗 **Cascading Dropdowns** — Parent-child dependent filtering
- ⚡ **Response Caching** — Configurable TTL for performance

### Branching Logic
- 🔀 **Show/Hide Questions** — Conditional visibility
- ⏭️ **Jump to Section** — Skip sections based on answers
- ✅ **Dynamic Required** — Make questions required conditionally
- 📝 **Autofill** — Pre-populate fields from other answers

### Response Management
- 📊 **Response List** — Filterable, searchable, paginated
- 📄 **Export** — CSV, Excel (XLSX), JSON formats
- 📈 **Analytics Dashboard** — Completion rates, drop-off analysis
- 📉 **Per-Question Charts** — Bar/pie charts for choice questions
- 🖨️ **Print View** — Print-friendly response layout

### Enterprise Features
- 🔐 **Role-Based Access** — Admin, Designer, Viewer, Responder
- 📧 **Email Notifications** — Submission alerts, confirmations
- 🔔 **Webhooks** — POST to external URLs with retry logic
- ✅ **Approval Workflows** — Multi-step sequential approvals
- 📱 **QR Codes** — Generate QR codes for form URLs
- 🖼️ **Embed Options** — iframe, modal, drawer embed codes

### Deployment
- 🐳 **Docker Ready** — Single container with nginx
- 🔒 **SSL Ready** — HTTPS configuration included
- ❤️ **Health Checks** — Container orchestration ready

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Django 5.0+ (Python 3.12), Django REST Framework |
| **Frontend** | TailwindCSS, Alpine.js, jQuery, SortableJS, Chart.js |
| **Database** | MySQL 8.0 |
| **Cache** | Redis 7 |
| **Deployment** | Docker, nginx, Gunicorn |
| **Auth** | Session + JWT (SSO-ready) |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- MySQL 8.0+
- Redis 7+ (optional, for caching)
- Node.js (for TailwindCSS development only)

### Development Setup

```bash
# Clone the repository
git clone <repository-url>
cd form-builder/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# For development/testing
pip install -r requirements-dev.txt

# Configure environment
cp .env.example .env
# Edit .env with your database credentials

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

### Access Points
- **Form Builder UI**: http://localhost:8000/
- **API**: http://localhost:8000/api/
- **API Documentation**: http://localhost:8000/api/docs/
- **Admin Panel**: http://localhost:8000/admin/

### Docker Deployment

```bash
cd docker
cp .env.example .env
# Edit .env with production settings

# Build and start
docker-compose up -d --build

# Run migrations
docker-compose exec app python manage.py migrate

# Create superuser
docker-compose exec app python manage.py createsuperuser
```

---

## 📁 Project Structure

```
form-builder/
├── backend/
│   ├── apps/
│   │   ├── core/           # Shared utilities, base models, permissions
│   │   ├── users/          # User management, roles
│   │   ├── authentication/ # Session/JWT auth providers
│   │   ├── forms/          # Form builder core (forms, sections, questions)
│   │   ├── responses/      # Response collection, answers, files
│   │   ├── datasources/    # Dynamic dropdown data sources
│   │   ├── logic/          # Branching logic engine
│   │   ├── webhooks/       # Webhook delivery with retry
│   │   ├── approvals/      # Multi-step approval workflows
│   │   └── analytics/      # Response analytics
│   ├── formbuilder/        # Django project configuration
│   │   └── settings/       # Split settings (base/dev/prod/test)
│   ├── templates/          # HTML templates (Jinja2)
│   ├── static/             # Static assets
│   ├── tests/              # Test suite
│   │   └── factories.py    # Factory Boy test data
│   ├── conftest.py         # Pytest fixtures
│   ├── pytest.ini          # Pytest configuration
│   └── requirements*.txt   # Dependencies
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── nginx/              # Nginx configuration
└── docs/
    ├── prd.md              # Product Requirements Document
    ├── deployment.md       # Deployment Guide
    └── api.md              # API Reference
```

---

## 🧪 Testing

The project includes a comprehensive test suite with pytest.

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=apps --cov-report=html

# Run specific app tests
pytest apps/users/tests.py -v

# Run only fast tests
pytest -m "not slow"

# Run only unit tests
pytest -m unit

# Re-run failed tests
pytest --lf
```

### Test Runner Script
```bash
python run_tests.py --help          # See all options
python run_tests.py --fast          # Exclude slow tests
python run_tests.py --app forms     # Specific app
python run_tests.py --coverage      # With coverage
```

---

## 📚 API Documentation

Full API documentation is available at `/api/docs/` (Swagger UI) or `/api/redoc/` (ReDoc).

### Authentication

**Session Auth (default)**:
```bash
POST /api/auth/login/
Content-Type: application/json

{"username": "user", "password": "pass"}
```

**JWT Auth**:
```bash
POST /api/auth/login/?auth_type=jwt
Content-Type: application/json

{"username": "user", "password": "pass"}
```

### Key Endpoints

| Category | Endpoint | Description |
|----------|----------|-------------|
| **Auth** | `POST /api/auth/login/` | User login |
| | `POST /api/auth/logout/` | User logout |
| | `POST /api/auth/register/` | User registration |
| | `GET /api/users/me/` | Current user profile |
| **Forms** | `GET /api/forms/` | List forms |
| | `POST /api/forms/` | Create form |
| | `POST /api/forms/{id}/publish/` | Publish form |
| | `POST /api/forms/{id}/duplicate/` | Duplicate form |
| **Sections** | `GET /api/forms/{id}/sections/` | List sections |
| | `POST /api/forms/{id}/sections/` | Create section |
| **Questions** | `GET /api/sections/{id}/questions/` | List questions |
| | `POST /api/sections/{id}/questions/` | Create question |
| **Responses** | `GET /api/forms/{id}/responses/` | List responses |
| | `GET /api/forms/{id}/responses/export/csv/` | Export CSV |
| | `GET /api/forms/{id}/responses/analytics/` | Analytics |
| **Data Sources** | `GET /api/datasources/` | List data sources |
| | `POST /api/datasources/{id}/test/` | Test connection |
| **Webhooks** | `GET /api/forms/{id}/webhooks/` | List webhooks |
| **Approvals** | `GET /api/approvals/pending/` | Pending approvals |
| | `POST /api/approvals/{id}/approve/` | Approve step |

---

## 👥 User Roles

| Role | Permissions |
|------|-------------|
| **Admin** | Full system access: users, forms, data sources, settings |
| **Designer** | Create/edit own forms, view shared forms |
| **Viewer** | Read-only access to shared responses |
| **Responder** | Submit public/internal forms only |

---

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | **Required** |
| `DEBUG` | Debug mode | `False` |
| `ALLOWED_HOSTS` | Comma-separated hosts | `localhost` |
| `DB_HOST` | MySQL host | `localhost` |
| `DB_PORT` | MySQL port | `3306` |
| `DB_NAME` | Database name | `formbuilder` |
| `DB_USER` | Database user | `root` |
| `DB_PASSWORD` | Database password | **Required** |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `EMAIL_HOST` | SMTP server | - |
| `EMAIL_PORT` | SMTP port | `587` |
| `UPLOAD_DIR` | File upload directory | `/var/uploads` |
| `MAX_FILE_SIZE` | Max upload size (bytes) | `10485760` (10MB) |

---

## 📖 Documentation

- [Product Requirements Document](docs/prd.md) — Full PRD with specifications
- [Deployment Guide](docs/deployment.md) — Docker deployment instructions
- [API Reference](docs/api.md) — Complete API documentation
- [Default Values Feature](docs/DEFAULT_VALUES_FEATURE.md) — Pre-fill fields with merge tags
- [Default Values Quick Start](docs/DEFAULT_VALUES_QUICK_START.md) — 5-minute guide
- [Contributing Guide](CONTRIBUTING.md) — Development guidelines

---

## 📈 Project Status

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Core Foundation (Auth, Users, API) | ✅ Complete |
| Phase 2 | Form CRUD (Forms, Sections, Questions) | ✅ Complete |
| Phase 3 | Form Builder UI (Drag-drop, Theme) | ✅ Complete |
| Phase 4 | Form Rendering (Traditional, Conversational) | ✅ Complete |
| Phase 5 | Response Collection (Submit, Files, Resume) | ✅ Complete |
| Phase 6 | Advanced Features (Data Sources, Logic) | ✅ Complete |
| Phase 7 | Response Management (Export, Analytics) | ✅ Complete |
| Phase 8 | Polish & Deployment (Email, Webhooks, Docker) | ✅ Complete |

**Total: 92/92 tasks completed (100%)**

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

---

## 📄 License

Proprietary - All rights reserved.
