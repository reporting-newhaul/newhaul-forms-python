# Dual-Mode Form Builder & Publisher

A web-based form builder and response platform supporting traditional, conversational (Typeform-style), and hybrid form modes.

## Features

- **Three Form Modes**: Traditional multi-field layouts, conversational one-question-at-a-time, or hybrid
- **Drag-and-Drop Builder**: Visual form builder with undo/redo support
- **Dynamic Data Sources**: Populate dropdowns from MySQL tables or REST APIs
- **Branching Logic**: Show/hide questions, skip sections, autofill based on answers
- **Response Management**: View, filter, export responses (CSV, XLSX, JSON)
- **Basic Analytics**: Completion rates, drop-off analysis, per-question charts
- **Webhooks**: Notify external systems on form submission
- **Docker Deployment**: Single-container production deployment with nginx

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Django 5.0+ (Python 3.12) |
| Frontend | TailwindCSS + HTML + jQuery |
| Database | MySQL 8.0 |
| Cache | Redis 7 |
| Deployment | Docker + nginx |

## Quick Start

### Development Setup

1. **Clone and setup virtual environment**:
   ```bash
   cd form-builder/backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

3. **Run migrations**:
   ```bash
   python manage.py migrate
   ```

4. **Create superuser**:
   ```bash
   python manage.py createsuperuser
   ```

5. **Run development server**:
   ```bash
   python manage.py runserver
   ```

6. **Access the application**:
   - API: http://localhost:8000/api/
   - Admin: http://localhost:8000/admin/
   - API Docs: http://localhost:8000/api/docs/

### Docker Deployment

1. **Configure environment**:
   ```bash
   cd docker
   cp .env.example .env
   # Edit .env with production settings
   ```

2. **Build and start**:
   ```bash
   docker-compose up -d --build
   ```

3. **Run migrations**:
   ```bash
   docker-compose exec formbuilder python manage.py migrate
   ```

4. **Create superuser**:
   ```bash
   docker-compose exec formbuilder python manage.py createsuperuser
   ```

## Project Structure

```
form-builder/
├── backend/
│   ├── apps/
│   │   ├── core/          # Shared utilities, base models
│   │   ├── users/         # User management
│   │   ├── authentication/# Session/JWT auth
│   │   ├── forms/         # Form builder core
│   │   ├── responses/     # Response collection
│   │   ├── datasources/   # Dynamic data sources
│   │   ├── logic/         # Branching logic engine
│   │   ├── webhooks/      # Webhook delivery
│   │   └── analytics/     # Basic analytics
│   ├── formbuilder/       # Django project config
│   ├── templates/         # HTML templates
│   ├── static/            # Static files
│   └── uploads/           # File uploads
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── nginx/
└── docs/
    └── prd.md             # Product Requirements Document
```

## API Documentation

Full API documentation is available at `/api/docs/` (Swagger UI) or `/api/redoc/` (ReDoc).

### Authentication

The API supports both session-based and JWT authentication:

**Session Auth (default)**:
```bash
POST /api/auth/login/
{"username": "user", "password": "pass"}
```

**JWT Auth**:
```bash
POST /api/auth/login/?auth_type=jwt
{"username": "user", "password": "pass"}
```

### Key Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/auth/login/` | User login |
| `POST /api/auth/logout/` | User logout |
| `POST /api/auth/register/` | User registration |
| `GET /api/users/me/` | Current user profile |
| `GET /api/forms/` | List forms |
| `POST /api/forms/` | Create form |
| `GET /api/forms/{id}/responses/` | List form responses |
| `GET /api/datasources/` | List data sources |

## User Roles

| Role | Permissions |
|------|-------------|
| Admin | Full system access |
| Designer | Create/edit forms |
| Viewer | Read-only responses |
| Responder | Submit forms only |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## License

Proprietary - All rights reserved.
