# Form Builder - System Overview
<!-- Updated: 2026-01-11 -->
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
| `responses` | Response collection, answers, file uploads, notification logs | `models.py`, `views.py`, `serializers.py` |
| `datasources` | Dynamic dropdowns from DB/API sources, multi-column support | `engine.py`, `models.py` |
| `logic` | Conditional show/hide/require/jump/autofill rules | `models.py` |
| `approvals` | Multi-step approval workflows with email notifications | `models.py`, `views.py` |
| `webhooks` | Submission notifications with HMAC signatures and retry logic | `models.py`, `views.py` |
| `database_actions` | Write form data to external databases with transformations | `models.py`, `sql_builder.py` |
| `analytics` | Response analytics and charts | `views.py` |
| `settings` | System-wide settings, UI themes, background images | `models.py`, `views.py` |
| `core` | Shared utilities: permissions, email, notifications engine | `notifications.py`, `email.py` |

### Frontend Templates (`backend/templates/`)

| Template | Purpose |
|----------|---------|
| `forms/builder.html` | Form builder with drag-and-drop, theme editor, webhooks, notifications |
| `forms/public.html` | Public form rendering (all modes: traditional/conversational/hybrid) |
| `forms/list.html` | Forms list with card/table views |
| `responses/list.html` | Response list with filters, search, export |
| `responses/detail.html` | Single response view/edit with all question types |
| `analytics/overview.html` | Analytics dashboard with charts |
| `database_actions/database_actions_list.html` | Admin UI for database actions |
| `datasources/admin/` | Admin UI for connections and datasources |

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
├── theme_config (JSON: colors, fonts, backgrounds, presets)
├── welcome_screen, thank_you_screen (JSON)
├── notification_config (JSON: multiple notifications with conditions)
├── confirmation_config (JSON: submission confirmations)
├── settings (JSON: default email config)
└── sections[] → FormSection
                 ├── title, description, mode
                 ├── order_index
                 └── questions[] → Question
                                   ├── type (22+ types)
                                   ├── label, description
                                   ├── required, config (JSON)
                                   ├── datasource_id (for dynamic dropdowns)
                                   ├── is_visible (for logic rules)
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
├── metadata (JSON: duration, device, question timing, etc.)
├── answers[] → ResponseAnswer
│               ├── question (nullable if deleted)
│               ├── question_label, question_type (preserved)
│               ├── question_order (for display ordering)
│               ├── value (single value)
│               └── values (array for checkbox, matrix, etc.)
├── files[] → FileUpload
└── notification_logs[] → NotificationLog
```

### Notification System

```
NotificationLog
├── form, response
├── notification_name, notification_event
├── status: pending | sent | failed | skipped
├── recipients (JSON list)
├── subject, from_email, reply_to
├── error_message, skip_reason
├── sent_at, retry_count
└── metadata (JSON: cc, bcc, attachments)
```

### Webhook System

```
Webhook
├── form
├── name, url, secret (HMAC)
├── events: [submission, update, delete]
├── is_active, headers (JSON)
├── max_retries (default: 5)
└── deliveries[] → WebhookDelivery
                   ├── event, payload (JSON)
                   ├── status: pending | success | failed | retrying
                   ├── response_status, response_body
                   ├── attempt, next_retry
                   ├── error_message, duration_ms
```

### Approval Workflows

```
ApprovalWorkflow
├── form (OneToOne)
├── name, is_active
├── require_all_steps, allow_self_approval
├── notify_on_submit, notify_on_complete
└── steps[] → ApprovalStep
              ├── order, name, description
              ├── approver_type: user | role | form_owner | manager
              ├── approvers (JSON list of user IDs)
              ├── role, timeout_hours
              ├── can_reject, rejection_returns_to
              └── require_comment

ApprovalRequest
├── response (OneToOne)
├── workflow
├── current_step, status
├── started_at, completed_at
├── final_approver, final_comment
└── step_actions[] → StepAction
```

### Database Actions

```
DatabaseAction
├── name, description, datasource
├── operation_type: INSERT | UPDATE | UPSERT | BULK_INSERT
├── target_table, where_conditions (JSON)
├── field_mappings (JSON: form_field → db_column + transformations)
├── execution_conditions (JSON), condition_logic: AND | OR
├── is_active, test_mode
└── logs[] → DatabaseActionLog
             ├── response_id, status, rows_affected
             ├── sql_executed, execution_time_ms
             └── error_message
```

### DataSources (Dynamic Dropdowns)

```
DatabaseConnection
├── name, description
├── db_type: mysql
├── host, port, database
├── username, password (encrypted)
├── query_timeout, max_rows
├── is_active, last_tested, last_test_success

DataSource
├── name, display_name, display_description
├── type: database | api
├── connection (FK to DatabaseConnection)
├── db_table, db_query, value_column, label_column
├── parent_column (for cascading)
├── return_all_columns (for multi-field population)
├── api_url, api_method, auth_type, auth_config
├── response_path, value_path, label_path
├── is_public, allowed_users (M2M)
├── cache_ttl, cached_data, last_cached
```

### UI Themes

```
Theme
├── name, slug (unique)
├── description
├── colors (JSON: color scheme configuration)
│   ├── background, text, text_secondary
│   ├── primary_50 through primary_900 (color scale)
│   ├── sidebar_bg, sidebar_text, sidebar_active_bg, sidebar_active_text
│   ├── header_bg, header_border
│   ├── card_bg, card_border, card_gradient
│   ├── success, warning, error, info
│   ├── border, border_dark
│   └── hover_bg, focus_ring
├── is_active (available for selection)
├── is_default (default theme for new users)
├── is_system (protected, cannot be deleted)
├── font_family (CSS font-family value)
└── custom_css (optional advanced styling)

DefaultBackgroundImage
├── name, image (uploaded file)
├── is_active, sort_order
└── uploaded_by (User)
```

**Built-in Themes:**
- **Form Builder** (default): Light theme with blue accents
- **Dark Dashboard**: Dark slate with blue gradients, cyan highlights

**User Theme Selection:**
- Stored in browser localStorage per user
- Applied via CSS variables injected in base.html
- Tailwind config dynamically updated with theme colors

### User Roles

| Role | Capabilities |
|------|--------------|
| `admin` | Full access, Django admin, all forms, datasource management |
| `designer` | Create/edit own forms, view responses, use public datasources |
| `viewer` | Read-only access to shared forms |
| `responder` | Submit responses to forms |

---

## Question Types

### Input Types
| Type | Description | Config Options |
|------|-------------|----------------|
| `text_short` | Single-line text | placeholder, max_length, default_value, readonly, datasource_id |
| `text_long` | Multi-line textarea | placeholder, max_length, rows |
| `number` | Numeric input | min, max, step, placeholder |
| `email` | Email with validation | placeholder |
| `phone` | Phone number input | placeholder, format |
| `date` | Date picker | min_date, max_date, default_value |
| `time` | Time picker | min_time, max_time |

### Selection Types
| Type | Description | Config Options |
|------|-------------|----------------|
| `radio` | Single choice (radio buttons) | options[], allow_other |
| `checkbox` | Multiple choice (checkboxes) | options[], min_selections, max_selections |
| `dropdown` | Static dropdown | options[], placeholder |
| `dropdown_dynamic` | Options from datasource | datasource_id |
| `dropdown_cascade` | Parent-child dropdowns | datasource_id, parent_question_id |
| `image_choice` | Radio with images | options[] with image_url |

### Special Types
| Type | Description | Config Options |
|------|-------------|----------------|
| `slider` | Range slider | min, max, step, show_value, display_type (stars, number_scale) |
| `signature` | Canvas signature pad | required |
| `geolocation` | GPS coordinates capture | accuracy |
| `file_upload` | File upload | allowed_types[], max_size, multiple |
| `matrix` | Rating grid (rows × columns) | rows[], columns[] |
| `input_table` | Text input grid | columns[], initial_rows |

### Content Blocks (non-input)
| Type | Description |
|------|-------------|
| `section_header` | Visual section divider with title |
| `content_image` | Image display with caption |
| `content_video` | YouTube/Vimeo embed |
| `content_html` | Custom HTML block |

---

## Form Modes

| Mode | Behavior |
|------|----------|
| **Traditional** | All sections/questions visible at once, single submit |
| **Conversational** | One question at a time, progress bar, next/back navigation, welcome/thank-you screens |
| **Hybrid** | Per-section mode (mix traditional and conversational sections) |

---

## Key Features

### Form Builder
- Drag-and-drop question palette (22+ types)
- Inline section/question editing
- Real-time preview (desktop/tablet/mobile responsive)
- Theme customization (colors, fonts, backgrounds, presets)
- Undo/redo with version history (Ctrl+Z/Y)
- Auto-save with status indicator (3-5 second debounce)
- Keyboard shortcuts support

### Notifications (Email)
- Multiple notifications per form
- Conditional logic to control when notifications send (AND/OR rules)
- Send-to options: static email, form field, routing rules
- Merge tags: `{form_title}`, `{field:123}`, `{all_fields}`, `{submission_date}`, etc.
- **Conditional blocks in email content** (Gravity Forms-style):
  ```
  [if field:123 is "VIP"]Welcome VIP![else]Welcome![/if]
  ```
- File attachments support
- Custom from name, reply-to, CC, BCC
- Notification logs with status tracking

### Default Values & Merge Tags
- Pre-populate fields with static values or merge tags
- Supported merge tags:
  - Date/Time: `{today}`, `{date:Y-m-d}`, `{time}`
  - User: `{user:email}`, `{user:name}`, `{user:first_name}`, `{user:last_name}`
  - Form: `{form:title}`, `{form:id}`
- Works with text, number, date, dropdown, radio, slider fields

### Webhooks
- Multiple webhooks per form
- Events: submission, update, delete
- HMAC-SHA256 signatures with secret key
- Custom headers support
- Automatic retry with exponential backoff (1min, 2min, 4min, 8min, 16min)
- Delivery logs with status, response body, error messages
- Test endpoint for validation

### Dynamic Dropdowns (DataSources)
- Database queries via secure connections
- External API endpoints with authentication (API Key, Bearer, Basic, OAuth2)
- Cascading/dependent dropdowns (parent-child filtering)
- Multi-column return for populating multiple fields
- Response caching with configurable TTL
- Role-based access control

### Cascading Text Fields
- Auto-fill text fields from datasource results
- Parent question filtering (cascading)
- Column selector for multi-column datasources
- Read-only option for auto-filled fields

### Conditional Logic Rules
- Show/hide questions based on other answers
- Make questions conditionally required
- Jump to specific question/section
- Autofill field from another field's value
- AND/OR logic combinators
- Client-side evaluation for instant feedback
- Server-side validation for security

### Database Actions
- Write form data to external databases on submission
- Operations: INSERT, UPDATE, UPSERT, BULK INSERT
- 27 data transformations (trim, lowercase, format_phone, etc.)
- 15 condition operators for conditional execution
- SQL preview with dry-run testing
- Execution logs with audit trail
- Security: parameterized queries, column whitelist

### Approval Workflows
- Multi-step sequential approval chains
- Approver types: specific users, roles, form owner, manager
- Configurable timeouts with auto-escalation
- Approve/reject with comments
- Email notifications at each step
- Rejection can return to previous step or cancel

### Response Collection
- Draft save/resume with localStorage + tokens
- Client + server-side validation
- File uploads with type/size validation
- Metadata capture: IP, user agent, duration, question timing
- Progress tracking (conversational mode)
- Submission limits (total and per-user)
- Scheduling: start/end dates

### Response Management
- Filterable, sortable, paginated list
- Full-text search across answers
- Inline response editing with type-appropriate controls
- Bulk delete
- Export: CSV, Excel (XLSX), JSON, PDF (individual)
- Analytics: completion rates, drop-off analysis, per-question charts
- Print view

### Access Control
- Form sharing with view/edit permissions
- Access types: public, internal (auth required), restricted (specific users)
- Scheduling: start/end dates
- Submission limits (total and per-user)
- Admin privileges (staff/superuser get full access)

---

## API Endpoints

### Authentication
- `POST /api/auth/login/` - Login (session or JWT with `?auth_type=jwt`)
- `POST /api/auth/logout/` - Logout
- `POST /api/auth/refresh/` - Refresh JWT token
- `POST /api/auth/register/` - User registration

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
- `GET /f/{slug}/` - Public form page
- `POST /f/{slug}/submit/` - Submit response
- `POST /f/{slug}/draft/` - Save draft
- `GET /f/{slug}/resume/{token}/` - Resume draft
- `POST /f/{slug}/upload/` - Upload file

### Webhooks
- `GET/POST /api/forms/{id}/webhooks/` - List/create webhooks
- `PATCH/DELETE /api/forms/{id}/webhooks/{id}/` - Webhook CRUD
- `POST /api/forms/{id}/webhooks/{id}/test/` - Test webhook
- `GET /api/forms/{id}/webhooks/{id}/logs/` - Delivery logs

### DataSources
- `GET /api/datasources/` - List available datasources
- `GET /api/datasources/{id}/options/` - Get options
- `GET /api/public/datasources/{id}/options/` - Public endpoint with parent filtering

### Database Actions
- `GET/POST /api/admin/database-actions/` - List/create actions
- `GET/PUT/DELETE /api/admin/database-actions/{id}/` - Action CRUD
- `POST /api/admin/database-actions/{id}/test/` - Dry-run test
- `GET/POST /api/forms/{id}/database-actions/` - Assign to form
- `GET /api/forms/{id}/database-actions/{id}/logs/` - Execution logs

### Approvals
- `GET /api/approvals/pending/` - Pending approvals for current user
- `POST /api/approvals/{id}/approve/` - Approve step
- `POST /api/approvals/{id}/reject/` - Reject step

### Settings & Themes
- `GET /api/settings/` - System settings (admin)
- `PATCH /api/settings/` - Update settings (admin)
- `GET /api/settings/public/` - Public settings (no auth)
- `GET /api/settings/themes/` - List available themes
- `GET /api/settings/themes/{id}/` - Get theme details
- `GET /api/settings/themes/default/` - Get default theme
- `GET /api/settings/themes/slug/{slug}/` - Get theme by slug
- `POST /api/settings/themes/` - Create theme (admin)
- `PATCH /api/settings/themes/{id}/` - Update theme (admin)
- `DELETE /api/settings/themes/{id}/` - Delete theme (admin, non-system only)
- `GET /api/settings/background-images/` - List background images (admin)
- `GET /api/settings/background-images/active/` - List active images (all users)

---

## File Structure

```
backend/
├── apps/
│   ├── authentication/    # Auth providers (JWT, session)
│   ├── users/             # User model, roles
│   ├── forms/             # Form, Section, Question, Option
│   ├── responses/         # Response, Answer, FileUpload, NotificationLog
│   ├── datasources/       # DatabaseConnection, DataSource, engine
│   ├── logic/             # Conditional logic rules
│   ├── approvals/         # Approval workflows
│   ├── webhooks/          # Webhook delivery
│   ├── database_actions/  # Database write actions
│   ├── analytics/         # Analytics views
│   ├── settings/          # System settings, UI themes, background images
│   └── core/              # Shared: permissions, email, notifications
├── formbuilder/
│   ├── settings/          # Django settings (base, dev, prod)
│   └── urls.py            # URL routing
├── templates/             # Django templates (Alpine.js)
├── static/                # Static files
└── uploads/               # Uploaded files

docs/
├── README.md              # Project readme
├── SYSTEM_OVERVIEW.md     # This file
├── api.md                 # API documentation
├── deployment.md          # Deployment guide
├── prd.md                 # Product requirements
├── ROLE_PERMISSIONS.md    # Role permissions matrix
├── NOTIFICATIONS.md       # Email notifications
├── CONDITIONAL_BLOCKS.md  # Dynamic email content
├── DEFAULT_VALUES.md      # Pre-fill fields with merge tags
├── BRANCHING_LOGIC.md     # Show/hide, jump rules
├── DATASOURCES.md         # Dynamic dropdowns
├── DATABASE_ACTIONS.md    # Write to external DBs
├── WEBHOOKS.md            # HTTP notifications
├── APPROVALS.md           # Approval workflows
```

---

## Testing

### Test Plan Location
`docs/COMPREHENSIVE_TEST_PLAN.md` - 156+ manual tests across 8 phases + integration tests

### Run Tests
```bash
cd backend
pytest
pytest --cov=apps --cov-report=html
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
2. Add rendering in `templates/forms/public.html` (both traditional and conversational)
3. Add builder config in `templates/forms/builder.html` (palette and config panel)
4. Add validation in `apps/responses/serializers.py`
5. Add display/edit in `templates/responses/detail.html`
6. Update notification formatting in `apps/core/notifications.py`

### Add a New API Endpoint
1. Create view in relevant app's `views.py`
2. Add URL pattern in app's `urls.py`
3. Add serializer if needed in `serializers.py`
4. Document in `docs/api.md`

### Modify Response Display
- List view: `templates/responses/list.html`
- Detail view: `templates/responses/detail.html`
- Export: `apps/responses/views.py` (export_csv, export_xlsx, export_pdf)
- Email formatting: `apps/core/notifications.py`

### Add a New Notification Feature
1. Update `notification_config` JSON schema in form model
2. Add UI in `templates/forms/builder.html` (notifications modal)
3. Update processing in `apps/core/notifications.py`
4. Add tests in `apps/core/tests/`

---

## Dependencies

### Backend (Python)
- Django 5.x + Django REST Framework
- djangorestframework-simplejwt (JWT auth)
- django-filter (filtering)
- openpyxl (Excel export)
- reportlab (PDF export)
- Pillow (image processing)
- mysql-connector-python (database connections)
- requests (API datasources, webhooks)
- cryptography (credential encryption)

### Frontend (CDN)
- Alpine.js (reactivity)
- TailwindCSS (styling)
- Signature Pad (signature capture)
- Chart.js (analytics charts)

---

## Configuration

### Key Settings
| Setting | Purpose |
|---------|---------|
| `DEFAULT_FROM_EMAIL` | Default sender email |
| `EMAIL_HOST`, `EMAIL_PORT` | SMTP configuration |
| `MEDIA_ROOT` | File upload directory |
| `MAX_UPLOAD_SIZE` | Maximum file size |
| `SECRET_KEY` | Django secret key |
| `SITE_URL` | Base URL for links in emails |

### System Settings (Admin)
- Default from email and name
- Email SMTP configuration
- File upload limits
- Rate limiting settings

---

## Recent Changes (2026-01)

### Conditional Blocks in Notifications (2026-01-11)
- Gravity Forms-style conditional content in emails
- Syntax: `[if field:123 is "value"]content[else]alternate[/if]`
- Operators: is, isnot, contains, greater_than, less_than, is_empty, etc.
- Nested conditions supported
- Documentation: `docs/CONDITIONAL_BLOCKS.md`

### Default Values Feature (2026-01-09)
- Pre-fill form fields with static values or merge tags
- User merge tags: `{user:email}`, `{user:name}`, etc.
- Form merge tags: `{form:title}`, `{form:id}`
- Date/time: `{today}`, `{time}`, `{date:Y-m-d}`
- Documentation: `docs/DEFAULT_VALUES.md`

### Cascading Text Fields (2026-01-09)
- Auto-fill text fields from datasource results
- Multi-column datasource support
- Read-only option for auto-filled fields
- Documentation: `docs/DATASOURCES.md`

### Webhooks Frontend (2026-01-07)
- Full webhook management UI in form builder
- Test webhook functionality
- Delivery logs with status and response details
- Documentation: `docs/WEBHOOKS.md`

### Database Actions (2026-01-07)
- Write form data to external databases
- 27 data transformations
- 15 condition operators
- Admin UI at `/data-management/database-actions/`
- Documentation: `docs/DATABASE_ACTIONS.md`