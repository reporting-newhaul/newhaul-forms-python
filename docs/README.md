# Dual-Mode Form Builder & Publisher
<!-- Updated: 2026-01-11 -->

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
- 🎨 **Drag-and-Drop Builder** — Visual form creation with pure Alpine.js drag-and-drop
- ↩️ **Undo/Redo** — Full version history support (Ctrl+Z/Y)
- 🎭 **Theme Editor** — Colors, fonts, backgrounds, presets
- 👁️ **Live Preview** — Real-time preview (desktop/tablet/mobile responsive)
- 📋 **22+ Question Types** — Text, email, dropdowns, file upload, signature, geolocation, matrix, input table, and more
- 🏷️ **Default Values** — Pre-fill fields with static text or dynamic merge tags ({today}, {user:email}, etc.)
- ⌨️ **Keyboard Shortcuts** — Efficient form building with keyboard navigation

### UI Themes
- 🎨 **Multiple Themes** — Switch between light and dark themes
- 🔧 **Extensible System** — Add unlimited custom themes via JSON configuration
- 🎭 **Built-in Themes** — Form Builder (default light) and Dark Dashboard
- 💾 **User Preferences** — Per-user theme selection persisted across sessions
- 🌈 **Color Customization** — Complete control over primary, secondary, accent, and semantic colors
- ✏️ **Custom CSS Support** — Advanced styling with custom CSS injection
- 📱 **Responsive Design** — Themes adapt to all screen sizes

### Dynamic Data
- 🗄️ **Database Sources** — Populate dropdowns from MySQL tables via secure connections
- 🌐 **API Sources** — Fetch options from REST APIs with authentication (API Key, Bearer, Basic, OAuth2)
- 🔗 **Cascading Dropdowns** — Parent-child dependent filtering
- 📝 **Cascading Text Fields** — Auto-fill text fields from datasource results
- 🔄 **Multi-Column Return** — Populate multiple fields from a single datasource query
- ⚡ **Response Caching** — Configurable TTL for performance
- 🔐 **Role-Based Access** — Control which designers can use each datasource

### Branching Logic
- 🔀 **Show/Hide Questions** — Conditional visibility
- ⏭️ **Jump to Question** — Skip to specific questions based on answers
- ✅ **Dynamic Required** — Make questions required conditionally
- 📝 **Autofill** — Pre-populate fields from other answers
- 🔧 **AND/OR Logic** — Complex condition combinators

### Email Notifications
- 📧 **Multiple Notifications** — Configure multiple notification emails per form
- 🎯 **Conditional Send** — AND/OR logic to control when notifications are sent
- 📬 **Send-To Options** — Static email, form field value, or routing rules
- 🏷️ **Merge Tags** — Dynamic content: {form_title}, {field:123}, {all_fields}, {submission_date}
- 📄 **Conditional Blocks** — Gravity Forms-style dynamic email content:
  ```
  [if field:123 is "VIP"]Welcome VIP![else]Welcome![/if]
  ```
- 📎 **File Attachments** — Include uploaded files in notification emails
- 📊 **Notification Logs** — Track delivery status, recipients, errors

### Webhooks
- 🔔 **Multiple Webhooks** — Configure multiple webhooks per form
- 📡 **Events** — Submission, update, delete triggers
- 🔐 **HMAC Signatures** — Secure webhook verification with secret keys
- 🔄 **Automatic Retry** — Exponential backoff (1min, 2min, 4min, 8min, 16min)
- 📋 **Delivery Logs** — Full audit trail with response body and status codes
- 🧪 **Test Endpoint** — Validate webhook configuration before going live

### Database Actions
- 💾 **Write to External Databases** — INSERT, UPDATE, UPSERT, BULK INSERT operations
- 🔧 **27 Data Transformations** — trim, lowercase, format_phone, validate_email, hash, etc.
- 🎯 **15 Condition Operators** — Conditional execution based on form values
- 👁️ **SQL Preview** — Dry-run testing with generated SQL preview
- 📊 **Execution Logs** — Full audit trail with rows affected and timing

### Response Management
- 📊 **Response List** — Filterable, searchable, paginated with card/table views
- 📄 **Export** — CSV, Excel (XLSX), JSON formats with filter support
- 📑 **PDF Export** — Individual response PDF generation
- 📈 **Analytics Dashboard** — Completion rates, drop-off analysis
- 📉 **Per-Question Charts** — Bar/pie charts for choice questions
- ✏️ **Inline Editing** — Edit responses with type-appropriate controls
- 🖨️ **Print View** — Print-friendly response layout
- 🔍 **Full-Text Search** — Search across all answer content

### Approval Workflows
- ✅ **Multi-Step Approvals** — Sequential approval chains
- 👥 **Approver Types** — Specific users, roles, form owner, manager
- ⏰ **Timeout & Escalation** — Auto-escalation after configurable timeout
- 💬 **Comments** — Approve/reject with comments
- 📧 **Email Notifications** — Automatic notifications at each step
- ↩️ **Rejection Handling** — Return to previous step or cancel workflow

### Access Control
- 🔐 **Role-Based Access** — Admin, Designer, Viewer, Responder
- 🤝 **Form Sharing** — Share forms with view/edit permissions
- 🌐 **Access Types** — Public, Internal (auth required), Restricted (specific users)
- 📅 **Scheduling** — Start/end dates for form availability
- 🔢 **Submission Limits** — Total and per-user limits

### Deployment
- 🐳 **Docker Ready** — Single container with nginx
- 🔒 **SSL Ready** — HTTPS configuration included
- ❤️ **Health Checks** — Container orchestration ready

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Django 5.0+ (Python 3.12), Django REST Framework |
| **Frontend** | TailwindCSS (CDN), Alpine.js, jQuery, SortableJS, Chart.js |
| **Database** | MySQL 8.0 |
| **Cache** | Django default (Redis optional via Docker) |
| **Deployment** | Docker, nginx, Gunicorn |
| **Auth** | Session + JWT (SSO-ready) |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- MySQL 8.0+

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

Docker deployment includes: **App** (Django + Gunicorn), **MySQL 8.0**, **Redis 7**, and **Nginx**.

```bash
cd docker
cp .env.example .env
# Edit .env with production settings

# Build and start (includes MySQL, Redis, Nginx)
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
│   │   ├── core/              # Shared utilities: permissions, email, notifications
│   │   ├── users/             # User management, roles
│   │   ├── authentication/    # Session/JWT auth providers
│   │   ├── forms/             # Form builder core (forms, sections, questions)
│   │   ├── responses/         # Response collection, answers, files, notification logs
│   │   ├── datasources/       # Dynamic dropdown data sources with connections
│   │   ├── logic/             # Branching logic engine
│   │   ├── webhooks/          # Webhook delivery with retry
│   │   ├── approvals/         # Multi-step approval workflows
│   │   ├── database_actions/  # Write form data to external databases
│   │   ├── analytics/         # Response analytics
│   │   └── settings/          # System-wide settings
│   ├── formbuilder/           # Django project configuration
│   │   └── settings/          # Split settings (base/dev/prod/test)
│   ├── templates/             # HTML templates (Alpine.js)
│   ├── static/                # Static assets
│   ├── tests/                 # Test suite
│   ├── conftest.py            # Pytest fixtures
│   ├── pytest.ini             # Pytest configuration
│   └── requirements*.txt      # Dependencies
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── nginx/                 # Nginx configuration
└── docs/
    ├── README.md              # This file
    ├── SYSTEM_OVERVIEW.md     # System architecture
    ├── prd.md                 # Product requirements
    ├── api.md                 # API reference
    ├── deployment.md          # Docker deployment
    ├── ROLE_PERMISSIONS.md    # Role permissions matrix
    ├── NOTIFICATIONS.md       # Email notifications
    ├── CONDITIONAL_BLOCKS.md  # Dynamic email content
    ├── DEFAULT_VALUES.md      # Pre-fill fields
    ├── BRANCHING_LOGIC.md     # Show/hide, jump rules
    ├── DATASOURCES.md         # Dynamic dropdowns
    ├── DATABASE_ACTIONS.md    # Write to external DBs
    ├── WEBHOOKS.md            # HTTP notifications
    └── APPROVALS.md           # Approval workflows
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
| **Auth** | `POST /api/auth/login/` | User login (session or JWT) |
| | `POST /api/auth/logout/` | User logout |
| | `POST /api/auth/register/` | User registration |
| | `GET /api/users/me/` | Current user profile |
| **Forms** | `GET /api/forms/` | List forms |
| | `POST /api/forms/` | Create form |
| | `POST /api/forms/{id}/publish/` | Publish form |
| | `POST /api/forms/{id}/duplicate/` | Duplicate form |
| **Sections** | `GET /api/forms/{id}/sections/` | List sections |
| | `POST /api/forms/{id}/sections/reorder/` | Reorder sections |
| **Questions** | `GET /api/forms/{id}/questions/` | List questions |
| | `POST /api/forms/{id}/questions/` | Create question |
| **Responses** | `GET /api/forms/{id}/responses/` | List responses |
| | `GET /api/forms/{id}/responses/export/csv/` | Export CSV |
| | `GET /api/forms/{id}/responses/export/xlsx/` | Export Excel |
| | `GET /api/responses/{id}/export/pdf/` | Export individual PDF |
| | `GET /api/forms/{id}/responses/analytics/` | Analytics data |
| **Data Sources** | `GET /api/datasources/` | List available datasources |
| | `GET /api/datasources/{id}/options/` | Get dropdown options |
| | `GET /api/public/datasources/{id}/options/` | Public endpoint |
| **Webhooks** | `GET /api/forms/{id}/webhooks/` | List webhooks |
| | `POST /api/forms/{id}/webhooks/{id}/test/` | Test webhook |
| | `GET /api/forms/{id}/webhooks/{id}/logs/` | Delivery logs |
| **Database Actions** | `GET /api/admin/database-actions/` | List actions |
| | `POST /api/admin/database-actions/{id}/test/` | Dry-run test |
| **Approvals** | `GET /api/approvals/pending/` | Pending approvals |
| | `POST /api/approvals/{id}/approve/` | Approve step |
| | `POST /api/approvals/{id}/reject/` | Reject step |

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
| `EMAIL_HOST` | SMTP server | - |
| `EMAIL_PORT` | SMTP port | `587` |
| `UPLOAD_DIR` | File upload directory | `/var/uploads` |
| `MAX_FILE_SIZE` | Max upload size (bytes) | `10485760` (10MB) |

---

## 📖 Documentation

### Core Documentation
- [System Overview](SYSTEM_OVERVIEW.md) — Quick reference guide to the codebase
- [Product Requirements Document](prd.md) — Full PRD with specifications
- [API Reference](api.md) — Complete API documentation
- [Deployment Guide](deployment.md) — Docker deployment instructions
- [Role Permissions](ROLE_PERMISSIONS.md) — Role permissions matrix

### Feature Documentation
- [Email Notifications](NOTIFICATIONS.md) — Email alerts with merge tags and routing
- [Conditional Blocks](CONDITIONAL_BLOCKS.md) — Dynamic email content
- [Default Values](DEFAULT_VALUES.md) — Pre-fill fields with merge tags
- [Branching Logic](BRANCHING_LOGIC.md) — Show/hide, jump, autofill rules
- [Data Sources](DATASOURCES.md) — Dynamic dropdowns and cascading fields
- [Database Actions](DATABASE_ACTIONS.md) — Write data to external DBs
- [Webhooks](WEBHOOKS.md) — HTTP notifications on form events
- [Approval Workflows](APPROVALS.md) — Multi-step approval chains
- [UI Themes](THEMES.md) — Customizable themes and color schemes

---

## 📈 Project Status

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Core Foundation (Auth, Users, API) | ✅ Complete (8/8) |
| Phase 2 | Form CRUD (Forms, Sections, Questions) | ✅ Complete (18/18) |
| Phase 3 | Form Builder UI (Drag-drop, Theme) | ✅ Complete (12/12) |
| Phase 4 | Form Rendering (Traditional, Conversational) | ✅ Complete (20/20) |
| Phase 5 | Response Collection (Submit, Files, Resume) | ✅ Complete (25/25) |
| Phase 6 | Advanced Features (Data Sources, Logic) | ✅ Complete (16/16) |
| Phase 7 | Response Management (Export, Analytics) | ✅ Complete (13/13) |
| Phase 8 | Polish & Deployment (Email, Webhooks, Docker) | 🔄 In Progress (7/20) |

**Testing Progress: 119/156 tests passed (76.3%)**

### Recent Additions (2026-01)
- ✅ Conditional blocks in email notifications (Gravity Forms-style)
- ✅ Default values with merge tags
- ✅ Cascading text fields with multi-column datasource support
- ✅ Full webhook management UI with delivery logs
- ✅ Database actions with 27 transformations and dry-run testing
- ✅ Email notifications with conditional logic and file attachments

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

---

## 📄 License

Proprietary - All rights reserved.
