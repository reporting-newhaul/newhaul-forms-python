<!--
  PRD: Dual-Mode Form Builder & Publisher
  Last Updated: 2025-12-07
  Cleaned up for agent consumption - structured for implementation
  
  Implementation Decisions (from clarification session):
  - Auth: Both Session AND JWT
  - SSO: Abstract auth provider interface now
  - Frontend: Interactive AJAX SPA-style
  - Drag-drop: SortableJS
  - Undo/Redo: Persist to server with version history
  - Logic Engine: Shared rule definition (client + server)
  - jump_to_section: Allow back-navigation
  - File uploads: Immediate async upload
  - File types: jpg, jpeg, png, gif, webp, pdf, mp4, webm, mov (configurable)
  - Approval workflows: Deferred to Phase 8
  - Webhooks: 5 retries (configurable), include delivery logs
  - Docker: Single container with nginx
-->

# Product Requirements Document (PRD)
## Dual-Mode Form Builder & Publisher

---

## Tech Stack

| Layer      | Technology                        |
|------------|-----------------------------------|
| Backend    | Django (Python)                   |
| Frontend   | TailwindCSS + HTML + JS/jQuery    |
| Database   | MySQL                             |
| Deployment | On-Prem via Docker                |
| Auth       | Session/JWT (SSO-ready for V2)    |

---

## 1. Product Overview

A web-based form builder and response platform supporting:

- **Traditional forms** — Multi-field, multi-page layouts
- **Conversational forms** — Typeform-style one-question-at-a-time
- **Hybrid forms** — Mix both experiences in a single form

**Core capabilities:** Dynamic dropdowns, branching logic, workflow automation, basic analytics, drag-and-drop builder for non-technical users.

---

## 2. Primary Objectives

1. Easy form creation for non-technical users
2. Enterprise-grade features (dynamic dropdowns, workflows, logic)
3. Support both traditional + conversational rendering
4. On-premise Docker deployment
5. Future-ready for SSO integration
6. Secure and scalable architecture

---

## 3. User Roles & Permissions

| Role          | Permissions                                           |
|---------------|-------------------------------------------------------|
| Admin         | Full access: users, datasources, themes, all forms    |
| Form Designer | Create/edit forms, access owned + shared forms        |
| Viewer        | Read-only access to shared responses                  |
| Responder     | Complete forms (public or authenticated)              |

**Access Rule:** Designers see only their own forms + forms explicitly shared with them.

---

## 4. Form Modes

### 4.1 Traditional Mode
- Pages/sections with multi-column layout
- Rich content blocks (text, images, videos)
- Standard form navigation (next/prev buttons)

### 4.2 Conversational Mode
- One question per screen
- Animated transitions between questions
- Auto-advance on answer selection
- Background image/video support
- Welcome screen + Thank-you screen

### 4.3 Hybrid Mode
- Section-level mode selection
- Seamlessly switch modes within a single form
- Each section can be traditional OR conversational

---

## 5. Form Builder Features

- Drag-and-drop question ordering
- Undo/redo functionality
- Advanced theming (fonts, colors, backgrounds)
- Live preview for both traditional + conversational modes
- Multi-column designer for traditional sections
- Dynamic data binding (database/API)
- Visual branching logic builder
- Reusable question groups (templates)

---

## 6. Supported Question Types

### Input Types
| Type               | Description                                    |
|--------------------|------------------------------------------------|
| `text_short`       | Single-line text input                         |
| `text_long`        | Multi-line textarea                            |
| `number`           | Numeric input with optional min/max            |
| `email`            | Email with format validation                   |
| `phone`            | Phone number input                             |

### Selection Types
| Type               | Description                                    |
|--------------------|------------------------------------------------|
| `radio`            | Single choice from options                     |
| `checkbox`         | Multiple choice from options                   |
| `dropdown`         | Static dropdown select                         |
| `dropdown_dynamic` | Dropdown populated from DB/API                 |
| `dropdown_cascade` | Cascading dropdown (dependent on parent)       |
| `image_choice`     | Select from image options                      |

### Special Types
| Type               | Description                                    |
|--------------------|------------------------------------------------|
| `slider`           | Range slider with min/max                      |
| `signature`        | Digital signature capture                      |
| `geolocation`      | GPS coordinates capture                        |
| `file_upload`      | File upload (max 5MB; images, PDF, video)      |
| `matrix`           | Grid/scale rating matrix                       |

### Content Blocks (non-input)
| Type               | Description                                    |
|--------------------|------------------------------------------------|
| `section_header`   | Section title/divider                          |
| `content_image`    | Display image                                  |
| `content_video`    | Embed video                                    |
| `content_html`     | Custom HTML block                              |

---

## 7. Dynamic Data Sources

### Source Types
- **Internal MySQL tables** — Query local database tables
- **External REST APIs** — Fetch from remote endpoints

### Features
- Cascading filters (child dropdown depends on parent selection)
- Parameterized lookups (pass form values as query params)
- Response caching with configurable TTL
- Authentication support for APIs (header/bearer token)

---

## 8. Branching Logic

### Supported Actions

| Action              | Description                                    |
|---------------------|------------------------------------------------|
| `show`              | Show a hidden question                         |
| `hide`              | Hide a visible question                        |
| `jump_to_section`   | Skip to specific section                       |
| `require`           | Make a question required                       |
| `unrequire`         | Make a question optional                       |
| `autofill`          | Pre-fill a field with a value                  |
| `end_form`          | End form submission early                      |
| `thank_you_screen`  | Show conditional thank-you screen              |

### Condition Operators
`equals`, `not_equals`, `contains`, `not_contains`, `greater_than`, `less_than`, `is_empty`, `is_not_empty`

---

## 9. Publishing & Access

### Form Status
| Status      | Description                          |
|-------------|--------------------------------------|
| `draft`     | Work in progress, not accessible     |
| `published` | Live and accepting responses         |
| `archived`  | Closed, read-only responses          |

### Access Types
| Type         | Description                          |
|--------------|--------------------------------------|
| `public`     | Anyone with link can respond         |
| `internal`   | Requires authentication              |
| `restricted` | Only specific users/groups           |

### Features
- Start/end date scheduling
- Submission limits (total or per-user)
- Sharing options: direct link, iframe embed, modal popup, drawer, QR code

---

## 10. Form Rendering & Submission

### Submission Features
- Auto-save drafts (periodic + on navigation)
- Resume later with unique resume token
- Local file storage (configurable path)
- Metadata capture: IP, device, browser, timestamp, user agent
- Client-side + server-side validation

---

## 11. Response Management

- Responses list with pagination
- Filter by date, status, user
- Export to CSV, XLSX, JSON
- Single response detail view
- Admin can edit submitted responses
- Print-friendly layout

---

## 12. Basic Analytics

- Total response count
- Completion rate (submitted / started)
- Drop-off summary by question
- Per-question response charts (bar, pie for choice fields)

---

## 13. Automations & Integrations

### Notifications
- Email to form designer on submission
- Email to admin on configurable events
- Confirmation email to respondent

### Webhooks & APIs
- Configurable webhook on submission
- Trigger internal APIs with form data
- Multi-step approval workflows

---

## 14. System Architecture

```mermaid
flowchart TD
    subgraph Client["Web Client (Tailwind + HTML + jQuery)"]
        A1["Form Builder UI"]
        A2["Traditional Renderer"]
        A3["Conversational Renderer"]
    end

    subgraph Backend["Django Backend"]
        B1["REST API (DRF)"]
        B2["Business Logic Layer"]
        B3["Logic Engine"]
        B4["Dynamic Data Source Engine"]
        B5["File Upload Handler"]
    end

    subgraph DB["MySQL Database"]
        C1["Forms / Questions / Sections"]
        C2["Responses / Answers"]
        C3["Users / Roles"]
        C4["Data Sources"]
    end

    subgraph Storage["Local Storage"]
        D1["Uploaded Files"]
    end

    Client -->|API Calls| Backend
    Backend -->|Reads/Writes| DB
    Backend -->|Stores Files| Storage
```

---

## 15. REST API Specification

### 15.1 Authentication

**POST** `/api/auth/login/`

```json
{
  "username": "user",
  "password": "pass"
}
```

**Response:** JWT token or session cookie

---

### 15.2 Forms

| Method | Endpoint                    | Description              |
|--------|-----------------------------|--------------------------|
| GET    | `/api/forms/`               | List accessible forms    |
| POST   | `/api/forms/`               | Create new form          |
| GET    | `/api/forms/{id}/`          | Get form definition      |
| PUT    | `/api/forms/{id}/`          | Update form              |
| DELETE | `/api/forms/{id}/`          | Delete form              |
| POST   | `/api/forms/{id}/publish/`  | Publish form             |

**Create Form Payload:**
```json
{
  "title": "Customer Survey",
  "description": "Feedback form",
  "mode": "traditional|conversational|hybrid"
}
```

---

### 15.3 Sections

| Method | Endpoint                       | Description              |
|--------|--------------------------------|--------------------------|
| GET    | `/api/forms/{id}/sections/`    | List form sections       |
| POST   | `/api/forms/{id}/sections/`    | Create section           |
| PUT    | `/api/sections/{id}/`          | Update section           |
| DELETE | `/api/sections/{id}/`          | Delete section           |

**Create Section Payload:**
```json
{
  "title": "Personal Info",
  "mode": "traditional|conversational",
  "order": 1
}
```

---

### 15.4 Questions

| Method | Endpoint                         | Description              |
|--------|----------------------------------|--------------------------|
| GET    | `/api/sections/{id}/questions/`  | List section questions   |
| POST   | `/api/sections/{id}/questions/`  | Create question          |
| PUT    | `/api/questions/{id}/`           | Update question          |
| DELETE | `/api/questions/{id}/`           | Delete question          |

**Create Question Payload:**
```json
{
  "type": "text|number|dropdown|dropdown_dynamic|file",
  "label": "Your Name",
  "required": true,
  "order": 1,
  "config": {
    "placeholder": "Type here...",
    "validation": {},
    "options": []
  }
}
```

---

### 15.5 Dynamic Data Sources

| Method | Endpoint                              | Description              |
|--------|---------------------------------------|--------------------------|
| GET    | `/api/datasources/`                   | List data sources        |
| POST   | `/api/datasources/`                   | Create data source       |
| GET    | `/api/datasources/{id}/`              | Get data source          |
| PUT    | `/api/datasources/{id}/`              | Update data source       |
| DELETE | `/api/datasources/{id}/`              | Delete data source       |
| GET    | `/api/datasources/{id}/options/`      | Get dropdown options     |

**Create Data Source Payload:**
```json
{
  "name": "Countries",
  "type": "database|api",
  "table_name": "countries",
  "value_field": "id",
  "label_field": "name",
  "config": {}
}
```

**Get Options Query Params:** `?filters=value&parent_value=123`

---

### 15.6 Logic Rules

| Method | Endpoint                    | Description              |
|--------|-----------------------------|--------------------------|
| GET    | `/api/forms/{id}/logic/`    | List form logic rules    |
| POST   | `/api/forms/{id}/logic/`    | Create logic rule        |
| PUT    | `/api/logic/{id}/`          | Update logic rule        |
| DELETE | `/api/logic/{id}/`          | Delete logic rule        |

**Create Logic Rule Payload:**
```json
{
  "conditions": [
    {
      "question_id": 4,
      "operator": "equals",
      "value": "Yes"
    }
  ],
  "actions": [
    {
      "type": "show",
      "target_question_id": 7
    }
  ]
}
```

---

### 15.7 Responses

| Method | Endpoint                       | Description              |
|--------|--------------------------------|--------------------------|
| POST   | `/api/forms/{id}/submit/`      | Submit form response     |
| GET    | `/api/forms/{id}/responses/`   | List form responses      |
| GET    | `/api/responses/{id}/`         | Get single response      |
| PUT    | `/api/responses/{id}/`         | Update response (admin)  |
| DELETE | `/api/responses/{id}/`         | Delete response          |

**Submit Response Payload:**
```json
{
  "answers": [
    {
      "question_id": 1,
      "value": "John Doe"
    },
    {
      "question_id": 2,
      "value": ["option1", "option2"]
    }
  ]
}
```

---

## 16. Database Schema (MySQL)

### 16.1 users

```sql
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(150) NOT NULL UNIQUE,
    email VARCHAR(254) NOT NULL UNIQUE,
    password VARCHAR(128) NOT NULL,
    role ENUM('admin', 'designer', 'viewer', 'responder') NOT NULL DEFAULT 'responder',
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

---

### 16.2 forms

```sql
CREATE TABLE forms (
    id INT PRIMARY KEY AUTO_INCREMENT,
    owner_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    mode ENUM('traditional', 'conversational', 'hybrid') NOT NULL DEFAULT 'traditional',
    status ENUM('draft', 'published', 'archived') NOT NULL DEFAULT 'draft',
    access_type ENUM('public', 'internal', 'restricted') NOT NULL DEFAULT 'public',
    start_date DATETIME NULL,
    end_date DATETIME NULL,
    submission_limit INT NULL,
    theme_config JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);
```

---

### 16.3 form_sections

```sql
CREATE TABLE form_sections (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    mode ENUM('traditional', 'conversational') NOT NULL DEFAULT 'traditional',
    order_index INT NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE
);
```

---

### 16.4 questions

```sql
CREATE TABLE questions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    section_id INT NOT NULL,
    type VARCHAR(50) NOT NULL,
    label TEXT NOT NULL,
    description TEXT,
    required BOOLEAN DEFAULT FALSE,
    order_index INT NOT NULL DEFAULT 0,
    config JSON,
    datasource_id INT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (section_id) REFERENCES form_sections(id) ON DELETE CASCADE,
    FOREIGN KEY (datasource_id) REFERENCES datasources(id) ON DELETE SET NULL
);
```

---

### 16.5 question_options

```sql
CREATE TABLE question_options (
    id INT PRIMARY KEY AUTO_INCREMENT,
    question_id INT NOT NULL,
    label VARCHAR(255) NOT NULL,
    value VARCHAR(255) NOT NULL,
    image_url VARCHAR(500),
    order_index INT NOT NULL DEFAULT 0,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);
```

---

### 16.6 datasources

```sql
CREATE TABLE datasources (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    type ENUM('database', 'api') NOT NULL,
    table_name VARCHAR(255),
    api_url VARCHAR(500),
    value_field VARCHAR(100) NOT NULL,
    label_field VARCHAR(100) NOT NULL,
    parent_field VARCHAR(100),
    config JSON,
    cache_ttl INT DEFAULT 300,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

---

### 16.7 logic_rules

```sql
CREATE TABLE logic_rules (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_id INT NOT NULL,
    name VARCHAR(255),
    conditions JSON NOT NULL,
    actions JSON NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    order_index INT NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE
);
```

---

### 16.8 form_responses

```sql
CREATE TABLE form_responses (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_id INT NOT NULL,
    user_id INT,
    status ENUM('partial', 'complete') NOT NULL DEFAULT 'partial',
    resume_token VARCHAR(64) UNIQUE,
    ip_address VARCHAR(45),
    user_agent TEXT,
    metadata JSON,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    submitted_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
```

---

### 16.9 form_response_answers

```sql
CREATE TABLE form_response_answers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    response_id INT NOT NULL,
    question_id INT NOT NULL,
    value TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (response_id) REFERENCES form_responses(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);
```

---

### 16.10 file_uploads

```sql
CREATE TABLE file_uploads (
    id INT PRIMARY KEY AUTO_INCREMENT,
    response_id INT NOT NULL,
    question_id INT NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_size INT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (response_id) REFERENCES form_responses(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);
```

---

### 16.11 form_shares

```sql
CREATE TABLE form_shares (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_id INT NOT NULL,
    user_id INT NOT NULL,
    permission ENUM('view', 'edit') NOT NULL DEFAULT 'view',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_share (form_id, user_id)
);
```

---

## 17. Implementation Order (Suggested)

### Phase 1: Core Foundation
1. Django project setup with DRF
2. User authentication (login/logout, session management)
3. User model with roles
4. Basic API structure

### Phase 2: Form CRUD
1. Forms model + API endpoints
2. Sections model + API endpoints
3. Questions model + API endpoints
4. Question options model

### Phase 3: Form Builder UI
1. Form builder layout (TailwindCSS)
2. Drag-and-drop question ordering
3. Question type components
4. Section management
5. Form settings panel

### Phase 4: Form Rendering
1. Traditional form renderer
2. Conversational form renderer
3. Mode switching logic
4. Client-side validation

### Phase 5: Response Collection
1. Form submission API
2. Auto-save drafts
3. Resume functionality
4. File upload handling
5. Response storage

### Phase 6: Advanced Features
1. Dynamic data sources
2. Cascading dropdowns
3. Branching logic engine
4. Logic builder UI

### Phase 7: Response Management
1. Response list view
2. Response detail view
3. Export functionality
4. Basic analytics

### Phase 8: Polish & Deployment
1. Email notifications
2. Webhooks
3. Docker configuration
4. Documentation

---

## 18. Config Schema Reference

### Question Config JSON Structure

```json
{
  "placeholder": "Enter text...",
  "help_text": "Additional instructions",
  "validation": {
    "min_length": 1,
    "max_length": 500,
    "pattern": "regex",
    "min": 0,
    "max": 100,
    "allowed_extensions": ["pdf", "jpg", "png"],
    "max_file_size": 5242880
  },
  "default_value": "",
  "columns": 1,
  "rows": 3,
  "show_character_count": false
}
```

### Theme Config JSON Structure

```json
{
  "primary_color": "#3B82F6",
  "background_color": "#FFFFFF",
  "text_color": "#1F2937",
  "font_family": "Inter",
  "background_image": "url or null",
  "background_video": "url or null",
  "logo_url": "url or null",
  "button_style": "rounded|square|pill",
  "progress_bar": true
}
```

### Logic Condition Structure

```json
{
  "question_id": 1,
  "operator": "equals|not_equals|contains|greater_than|less_than|is_empty|is_not_empty",
  "value": "comparison_value"
}
```

### Logic Action Structure

```json
{
  "type": "show|hide|require|unrequire|jump_to_section|autofill|end_form",
  "target_question_id": 5,
  "target_section_id": 2,
  "value": "autofill_value"
}
```

---

## 19. File Storage Structure

```
/uploads/
  /{form_id}/
    /{response_id}/
      /{question_id}/
        {uuid}_{original_filename}
```

---

## 20. Environment Variables

```env
# Django
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_HOST=localhost
DB_PORT=3306
DB_NAME=formbuilder
DB_USER=root
DB_PASSWORD=password

# File Storage
UPLOAD_DIR=/var/uploads
MAX_FILE_SIZE=5242880

# Email (optional)
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USER=noreply@example.com
EMAIL_PASSWORD=password

# Security
CORS_ORIGINS=http://localhost:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000
```

---

## 21. Implementation Checklist

> **Status Legend:** ✅ Complete | 🔄 In Progress | ⏳ Pending | ❌ Blocked

### Phase 1: Core Foundation
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 1.1 Project Structure | Django project setup with modular app structure |
| ✅ | 1.2 Settings Configuration | Split settings (base/dev/prod) with environment variables |
| ✅ | 1.3 Custom User Model | User model with roles (admin, designer, viewer, responder) |
| ✅ | 1.4 Abstract Auth Provider | Base auth interface for Session/JWT/future SSO |
| ✅ | 1.5 Session Authentication | Django session-based auth implementation |
| ✅ | 1.6 JWT Authentication | JWT token auth with djangorestframework-simplejwt |
| ✅ | 1.7 Auth API Endpoints | Login, logout, refresh, user profile endpoints |
| ✅ | 1.8 Base API Configuration | DRF setup, pagination, error handling, permissions |
| ✅ | 1.9 Docker Setup | Dockerfile + docker-compose with nginx |
| ✅ | 1.10 Database Migrations | Initial migration for User model |

### Phase 2: Form CRUD
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 2.1 Form Model | Forms table with mode, status, access_type, theme_config |
| ✅ | 2.2 Form API Endpoints | CRUD + publish/archive actions |
| ✅ | 2.3 Form Versioning | Version history for undo/redo support |
| ✅ | 2.4 Section Model | Form sections with mode override for hybrid |
| ✅ | 2.5 Section API Endpoints | CRUD + reorder sections |
| ✅ | 2.6 Question Model | Questions with type, config JSON, order |
| ✅ | 2.7 Question API Endpoints | CRUD + reorder questions |
| ✅ | 2.8 Question Options Model | Static options for radio/checkbox/dropdown |
| ✅ | 2.9 Form Shares Model | Share forms with users (view/edit permissions) |
| ✅ | 2.10 Form Shares API | Share/unshare forms, list shared forms |

### Phase 3: Form Builder UI
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 3.1 Base Layout Template | TailwindCSS layout with sidebar, header, main area |
| ✅ | 3.2 Form List View | Dashboard showing owned + shared forms |
| ✅ | 3.3 Form Builder Shell | Main builder interface with panels |
| ✅ | 3.4 Question Palette | Draggable question type components |
| ✅ | 3.5 Section Manager | Add/edit/delete/reorder sections |
| ✅ | 3.6 Question Editor | Edit question properties, validation, options |
| ✅ | 3.7 Drag-Drop (SortableJS) | Drag questions between sections, reorder |
| ✅ | 3.8 Undo/Redo UI | Toolbar buttons + keyboard shortcuts |
| ✅ | 3.9 Form Settings Panel | Title, description, mode, access, scheduling |
| ✅ | 3.10 Theme Editor | Colors, fonts, backgrounds, button styles |
| ✅ | 3.11 Live Preview Toggle | Switch between traditional/conversational preview |
| ✅ | 3.12 Auto-save Indicator | Show save status in UI |

### Phase 4: Form Rendering
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 4.1 Public Form Endpoint | Serve published forms by ID/slug |
| ✅ | 4.2 Traditional Renderer | Multi-column, multi-section layout |
| ✅ | 4.3 Conversational Renderer | One question per screen with animations |
| ✅ | 4.4 Hybrid Mode Switching | Render sections according to their mode |
| ✅ | 4.5 Question Type Components | Render all 18 question types |
| ✅ | 4.6 Client-side Validation | Required, format, min/max, pattern validation |
| ✅ | 4.7 Progress Indicator | Progress bar for both modes |
| ✅ | 4.8 Navigation Controls | Next/prev buttons, keyboard navigation |
| ✅ | 4.9 Welcome Screen | Customizable welcome screen for conversational |
| ✅ | 4.10 Thank You Screen | Customizable completion screen |

### Phase 5: Response Collection
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 5.1 Response Model | form_responses table with metadata |
| ✅ | 5.2 Answer Model | form_response_answers with value storage |
| ✅ | 5.3 Submit API Endpoint | Validate and store complete submission |
| ✅ | 5.4 Auto-save Draft API | Periodic save of partial responses |
| ✅ | 5.5 Resume Token System | Generate/validate unique resume tokens |
| ✅ | 5.6 Resume Form Endpoint | Load partial response by token |
| ✅ | 5.7 File Upload Model | file_uploads table with metadata |
| ✅ | 5.8 File Upload API | Immediate async upload endpoint |
| ✅ | 5.9 File Type Validation | Configurable allowed extensions |
| ✅ | 5.10 Server-side Validation | Re-validate all answers on submit |
| ✅ | 5.11 Metadata Capture | IP, user agent, device info, timestamps |

### Phase 6: Advanced Features
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 6.1 DataSource Model | datasources table for DB/API sources |
| ✅ | 6.2 DataSource API | CRUD + test connection endpoint |
| ✅ | 6.3 DB Query Engine | Execute queries against MySQL tables |
| ✅ | 6.4 API Fetch Engine | Fetch from external APIs with auth |
| ✅ | 6.5 Response Caching | TTL-based cache for datasource results |
| ✅ | 6.6 Cascading Dropdowns | Parent-child filtering with parent_field |
| ✅ | 6.7 Logic Rules Model | logic_rules table with conditions/actions JSON |
| ✅ | 6.8 Shared Logic Engine | Python + JS rule evaluation (same logic) |
| ✅ | 6.9 Client-side Logic | Real-time show/hide/require in browser |
| ✅ | 6.10 Server-side Logic | Validate logic on submission |
| ✅ | 6.11 Logic Builder UI | Visual rule creator in form builder |
| ✅ | 6.12 Jump-to-Section | Navigate to section (allow back) |

### Phase 7: Response Management
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 7.1 Response List View | Paginated table with filters |
| ✅ | 7.2 Response Detail View | View single response with all answers |
| ✅ | 7.3 Response Edit (Admin) | Admin can modify submitted responses |
| ✅ | 7.4 Response Delete | Soft/hard delete responses |
| ✅ | 7.5 Export CSV | Download responses as CSV |
| ✅ | 7.6 Export XLSX | Download responses as Excel |
| ✅ | 7.7 Export JSON | Download responses as JSON |
| ✅ | 7.8 Print View | Print-friendly response layout |
| ✅ | 7.9 Analytics Dashboard | Response count, completion rate |
| ✅ | 7.10 Drop-off Analysis | Show where users abandon form |
| ✅ | 7.11 Question Charts | Bar/pie charts for choice questions |

### Phase 8: Polish & Deployment
| Status | Task | Description |
|--------|------|-------------|
| ✅ | 8.1 Email Service | Abstract email provider interface |
| ✅ | 8.2 Submission Notifications | Email to designer on new response |
| ✅ | 8.3 Admin Notifications | Configurable admin alerts |
| ✅ | 8.4 Respondent Confirmation | Send confirmation email to respondent |
| ✅ | 8.5 Webhook Model | Store webhook configs per form |
| ✅ | 8.6 Webhook Delivery | POST to webhook URL on submission |
| ✅ | 8.7 Webhook Retry Logic | 5 retries with exponential backoff |
| ✅ | 8.8 Webhook Delivery Logs | Log all webhook attempts/responses |
| ✅ | 8.9 QR Code Generation | Generate QR codes for form URLs |
| ✅ | 8.10 Embed Options | iframe, modal, drawer embed codes |
| ✅ | 8.11 Docker Optimization | Production-ready container config |
| ✅ | 8.12 Nginx Configuration | Reverse proxy, static files, SSL ready |
| ✅ | 8.13 Health Check Endpoint | /health for container orchestration |
| ✅ | 8.14 API Documentation | OpenAPI/Swagger docs |
| ✅ | 8.15 User Documentation | Admin and designer guides |
| ✅ | 8.16 Approval Workflows | Multi-step approval with sequential steps, role-based approvers, notifications |

---

## 22. Progress Summary

| Phase | Total Tasks | Completed | Progress |
|-------|-------------|-----------|----------|
| Phase 1: Core Foundation | 10 | 10 | 100% |
| Phase 2: Form CRUD | 10 | 10 | 100% |
| Phase 3: Form Builder UI | 12 | 12 | 100% |
| Phase 4: Form Rendering | 10 | 10 | 100% |
| Phase 5: Response Collection | 11 | 11 | 100% |
| Phase 6: Advanced Features | 12 | 12 | 100% |
| Phase 7: Response Management | 11 | 11 | 100% |
| Phase 8: Polish & Deployment | 16 | 16 | 100% |
| **TOTAL** | **92** | **92** | **100%** |

---

## 23. Testing

The project includes a comprehensive test suite using pytest.

### Test Structure

```
backend/
├── conftest.py                 # Shared fixtures
├── pytest.ini                  # Pytest configuration
├── tests/
│   ├── factories.py            # Factory Boy model factories
│   └── test_integration.py     # Integration tests
└── apps/
    ├── users/tests.py          # User tests
    ├── forms/tests.py          # Form tests
    ├── responses/tests.py      # Response tests
    ├── approvals/tests.py      # Approval tests
    └── webhooks/tests.py       # Webhook tests
```

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=apps --cov-report=html

# Specific app
pytest apps/forms/tests.py -v

# Fast tests only
pytest -m "not slow"
```

### Test Coverage Targets

| Module | Target Coverage |
|--------|-----------------|
| Core | 80% |
| Users | 90% |
| Forms | 85% |
| Responses | 85% |
| Logic | 75% |
| Overall | 70% minimum |

---

## 24. Change Log

| Date | Changes |
|------|---------|
| 2025-12-07 | Initial PRD created |
| 2025-12-07 | Added implementation checklist (92 tasks across 8 phases) |
| 2025-12-07 | Documented implementation decisions from clarification session |
| 2025-12-07 | Phase 1 implementation: Project structure, settings, User model, auth providers, API config, Docker |
| 2025-12-07 | Phase 2 implementation: Form, Section, Question, Option, Share, Version models + APIs |
| 2025-12-07 | Phase 3 implementation: Form Builder UI with TailwindCSS, Alpine.js, SortableJS drag-drop |
| 2025-12-07 | Phase 4 partial: Public form rendering (traditional + conversational modes) |
| 2025-12-07 | Phase 5 implementation: Response collection, file uploads, draft/resume system |
| 2025-12-07 | Phase 3 complete: Theme Editor with colors, fonts, presets, background images |
| 2025-12-07 | Phase 4 complete: All 18 question types, hybrid mode, welcome screen |
| 2025-12-07 | Phase 6 complete: DataSource models/API, Logic rules, client-side evaluation, Logic Builder UI |
| 2025-12-07 | Phase 7 complete: Response list/detail/edit, CSV/XLSX/JSON export, Analytics dashboard, Drop-off analysis, Charts |
| 2025-12-07 | Phase 8 complete: Email service, Webhooks with retry, Docker/Nginx production config, QR codes, Embeds, Documentation |
| 2025-12-07 | Task 8.16 Approval Workflows implemented: ApprovalWorkflow, ApprovalStep, ApprovalRequest models with multi-step sequential approval, role-based approvers, email notifications |
| 2025-12-07 | Test suite implemented: pytest, Factory Boy, comprehensive tests for all apps |
| 2025-12-07 | Documentation updated: README, deployment guide, API reference, contributing guide |
| 2025-12-07 | **PROJECT COMPLETE** - All 92 tasks finished |
