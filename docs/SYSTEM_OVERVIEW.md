# Form Builder - System Overview
<!-- Created: 2025-12-23 -->
<!-- Description: Quick reference guide for understanding the Form Builder codebase -->

## Quick Start

This is a **Django REST Framework + Alpine.js + TailwindCSS** form builder application for creating, publishing, and collecting responses from customizable forms.

**Dev Server:**
```bash
cd backend
.\venv\Scripts\activate
python manage.py runserver
```

**Access:** http://127.0.0.1:8000

---

## Architecture

### Backend Apps (`backend/apps/`)

| App | Purpose | Key Files |
|-----|---------|-----------|
| `authentication` | JWT + session-based auth with dual providers | `views.py`, `providers/` |
| `users` | User management with roles | `models.py`, `serializers.py` |
| `forms` | Forms, sections, questions, options, sharing, versioning | `models.py`, `views.py`, `ui_views.py` |
| `responses` | Response collection, answers, file uploads | `models.py`, `views.py`, `serializers.py` |
| `datasources` | Dynamic dropdowns from DB/API sources | `engine.py`, `models.py` |
| `logic` | Conditional show/hide/require rules | `models.py` |
| `approvals` | Multi-step approval workflows | `models.py`, `views.py` |
| `webhooks` | Submission notifications with retry logic | `models.py`, `views.py` |
| `analytics` | Response analytics and charts | `views.py` |
| `settings` | System-wide settings | `models.py` |

### Frontend Templates (`backend/templates/`)

| Template | Purpose |
|----------|---------|
| `forms/builder.html` | Form builder with drag-and-drop |
| `forms/public.html` | Public form rendering (all modes) |
| `forms/list.html` | Forms list with card/table views |
| `responses/list.html` | Response list with filters, export |
| `responses/detail.html` | Single response view/edit |
| `analytics/overview.html` | Analytics dashboard |

---

## Data Models

### Core Models

```
Form
├── owner (User)
├── title, description, slug
├── mode: traditional | conversational | hybrid
├── status: draft | published | archived
├── access_type: public | internal | restricted
├── start_date, end_date, submission_limit
├── theme_config (JSON)
├── welcome_screen, thank_you_screen (JSON)
└── sections[] → FormSection
                 ├── title, description, mode
                 ├── order_index
                 └── questions[] → Question
                                   ├── type (18+ types)
                                   ├── label, description
                                   ├── required, config (JSON)
                                   ├── order_index
                                   └── options[] → QuestionOption
```

```
FormResponse
├── form (Form)
├── respondent (User, nullable for anonymous)
├── status: draft | partial | submitted
├── resume_token (for save/resume)
├── submitted_at, ip_address, user_agent
├── metadata (JSON: duration, device, etc.)
└── answers[] → ResponseAnswer
                ├── question (nullable if deleted)
                ├── question_label, question_type (preserved)
                ├── question_order (for display ordering)
                ├── value (single value)
                └── values (array for checkbox, matrix, etc.)
```

### User Roles

| Role | Capabilities |
|------|--------------|
| `admin` | Full access, Django admin, all forms |
| `designer` | Create/edit own forms, view responses |
| `viewer` | Read-only access to shared forms |
| `responder` | Submit responses to forms |

---

## Question Types

### Input Types
| Type | Description |
|------|-------------|
| `text_short` | Single-line text input |
| `text_long` | Multi-line textarea |
| `number` | Numeric input with min/max |
| `email` | Email with validation |
| `phone` | Phone number input |
| `date` | Date picker with restrictions |
| `time` | Time picker with min/max |

### Selection Types
| Type | Description |
|------|-------------|
| `radio` | Single choice (radio buttons) |
| `checkbox` | Multiple choice (checkboxes) |
| `dropdown` | Static dropdown |
| `dropdown_dynamic` | Options from datasource |
| `dropdown_cascade` | Parent-child dropdowns |
| `image_choice` | Radio with images |

### Special Types
| Type | Description |
|------|-------------|
| `slider` | Range slider (supports stars, number_scale) |
| `signature` | Canvas signature pad |
| `geolocation` | GPS coordinates capture |
| `file_upload` | File upload with validation |
| `matrix` | Rating grid (rows × columns) |
| `input_table` | Text input grid |

### Content Blocks (non-input)
| Type | Description |
|------|-------------|
| `section_header` | Visual section divider |
| `content_image` | Image display |
| `content_video` | YouTube/Vimeo embed |
| `content_html` | Custom HTML block |

---

## Form Modes

| Mode | Behavior |
|------|----------|
| **Traditional** | All sections/questions visible at once, single submit |
| **Conversational** | One question at a time, progress bar, next/back navigation |
| **Hybrid** | Per-section mode (some traditional, some conversational) |

---

## API Endpoints

### Authentication
- `POST /api/auth/login/` - Login (returns JWT or session)
- `POST /api/auth/logout/` - Logout
- `POST /api/auth/refresh/` - Refresh JWT token

### Forms
- `GET/POST /api/forms/` - List/create forms
- `GET/PATCH/DELETE /api/forms/{id}/` - Form CRUD
- `POST /api/forms/{id}/duplicate/` - Duplicate form
- `POST /api/forms/{id}/publish/` - Publish form
- `GET/POST /api/forms/{id}/sections/` - Section management
- `POST /api/forms/{id}/sections/reorder/` - Reorder sections
- `GET/POST /api/forms/{id}/questions/` - Question management

### Responses
- `GET /api/forms/{id}/responses/` - List responses
- `GET/PATCH/DELETE /api/responses/{id}/` - Response CRUD
- `GET /api/forms/{id}/responses/export/csv/` - CSV export
- `GET /api/forms/{id}/responses/export/xlsx/` - Excel export
- `GET /api/forms/{id}/responses/export/json/` - JSON export
- `GET /api/responses/{id}/export/pdf/` - PDF export
- `GET /api/forms/{id}/responses/analytics/` - Analytics data
- `GET /api/forms/{id}/responses/charts/` - Chart data

### Public Submission
- `POST /f/{slug}/submit/` - Submit response
- `POST /f/{slug}/draft/` - Save draft
- `GET /f/{slug}/resume/{token}/` - Resume draft
- `POST /f/{slug}/upload/` - Upload file

---

## Key Features

### Form Builder
- Drag-and-drop question palette
- Inline section/question editing
- Real-time preview (responsive: desktop/tablet/mobile)
- Theme customization (colors, fonts, backgrounds)
- Undo/redo with version history
- Auto-save with status indicator

### Response Collection
- Draft save/resume functionality
- Client + server-side validation
- File uploads with type/size validation
- Metadata capture (IP, user agent, duration)
- Progress tracking (conversational mode)

### Response Management
- Filterable, sortable, paginated list
- Inline response editing
- Bulk delete
- Export: CSV, Excel, JSON, PDF
- Analytics dashboard with charts

### Access Control
- Form sharing with view/edit permissions
- Access types: public, internal (auth required), restricted (specific users)
- Scheduling: start/end dates
- Submission limits (total and per-user)

---

## File Structure

```
backend/
├── apps/
│   ├── authentication/    # Auth providers (JWT, session)
│   ├── users/             # User model, roles
│   ├── forms/             # Form, Section, Question, Option
│   ├── responses/         # Response, Answer, FileUpload
│   ├── datasources/       # Dynamic dropdown sources
│   ├── logic/             # Conditional logic rules
│   ├── approvals/         # Approval workflows
│   ├── webhooks/          # Webhook delivery
│   ├── analytics/         # Analytics views
│   └── settings/          # System settings
├── formbuilder/
│   ├── settings/          # Django settings (base, dev, prod)
│   └── urls.py            # URL routing
├── templates/             # Django templates (Alpine.js)
├── static/                # Static files
└── uploads/               # Uploaded files

docs/
├── api.md                 # API documentation
├── deployment.md          # Deployment guide
├── prd.md                 # Product requirements
└── ROLE_PERMISSIONS.md    # Role permissions matrix
```

---

## Testing

### Test Plan Location
`COMPREHENSIVE_TEST_PLAN.md` - 150 manual tests across 8 phases

### Run Tests
```bash
cd backend
pytest
```

### Test Users
| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | admin |
| designer1 | designer123 | designer |
| designer2 | designer123 | designer |
| viewer1 | viewer123 | viewer |
| responder1 | responder123 | responder |

---

## Common Tasks

### Add a New Question Type
1. Add to `QuestionType` enum in `apps/forms/models.py`
2. Add rendering in `templates/forms/public.html`
3. Add builder config in `templates/forms/builder.html`
4. Add validation in `apps/responses/serializers.py`
5. Add display/edit in `templates/responses/detail.html`

### Add a New API Endpoint
1. Create view in relevant app's `views.py`
2. Add URL pattern in app's `urls.py`
3. Add serializer if needed in `serializers.py`
4. Document in `docs/api.md`

### Modify Response Display
- List view: `templates/responses/list.html`
- Detail view: `templates/responses/detail.html`
- Export: `apps/responses/views.py` (export_csv, export_xlsx, export_pdf)

---

## Dependencies

### Backend (Python)
- Django 6W.x + Django REST Framework
- djangorestframework-simplejwt (JWT auth)
- django-filter (filtering)
- openpyxl (Excel export)
- reportlab (PDF export)
- Pillow (image processing)

### Frontend (CDN)
- Alpine.js (reactivity)
- TailwindCSS (styling)
- Signature Pad (signature capture)

