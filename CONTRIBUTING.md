# Contributing to Form Builder

Thank you for your interest in contributing to Form Builder! This document provides guidelines and information for contributors.

---

## Table of Contents

1. [Development Setup](#development-setup)
2. [Code Style](#code-style)
3. [Testing](#testing)
4. [Git Workflow](#git-workflow)
5. [Pull Request Process](#pull-request-process)
6. [Documentation](#documentation)

---

## Development Setup

### Prerequisites

- Python 3.12+
- MySQL 8.0+
- Redis 7+ (optional)
- Git

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd form-builder/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Setup environment
cp .env.example .env
# Edit .env with your local settings

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

### Development Tools

```bash
# Run linters
flake8 apps/
mypy apps/

# Format code
black apps/
isort apps/

# Run tests
pytest

# Run tests with coverage
pytest --cov=apps --cov-report=html
```

---

## Code Style

### Python

We follow **PEP 8** with some modifications:

- Line length: 100 characters
- Use **Black** for formatting
- Use **isort** for import sorting

```python
# Good
from django.db import models
from rest_framework import serializers

from apps.core.models import TimeStampedModel


class MyModel(TimeStampedModel):
    """
    Model docstring describing purpose.
    
    Attributes:
        name: The model name.
        value: The model value.
    """
    
    name = models.CharField(max_length=255)
    value = models.IntegerField(default=0)
    
    def my_method(self):
        """
        Method docstring.
        
        @return: Description of return value.
        """
        return self.value * 2
```

### PHPDoc-style Docstrings

All functions and methods must have docstrings:

```python
def calculate_total(items, tax_rate=0.1):
    """
    Calculate total with tax.
    
    @param items: List of item prices.
    @param tax_rate: Tax rate as decimal (default 0.1).
    @return: Total price with tax applied.
    @raises ValueError: If items list is empty.
    """
    if not items:
        raise ValueError("Items list cannot be empty")
    
    subtotal = sum(items)
    return subtotal * (1 + tax_rate)
```

### JavaScript

- Use **ES6+** syntax
- Use **const** and **let**, never **var**
- Use arrow functions where appropriate

```javascript
// Good
const processData = (items) => {
    return items.map(item => ({
        ...item,
        processed: true
    }));
};

// Event handlers
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});
```

### HTML/Templates

- Use semantic HTML5
- Follow TailwindCSS conventions
- Use Alpine.js for interactivity

```html
<!-- Good -->
<article class="bg-white rounded-lg shadow p-6">
    <header class="mb-4">
        <h2 class="text-xl font-semibold text-gray-900">{{ title }}</h2>
    </header>
    <div class="prose" x-data="{ expanded: false }">
        <!-- Content -->
    </div>
</article>
```

---

## Testing

### Running Tests

```bash
# All tests
pytest

# Specific app
pytest apps/users/tests.py

# Specific test
pytest apps/users/tests.py::TestUserModel::test_create_user

# With coverage
pytest --cov=apps --cov-report=html

# Only fast tests
pytest -m "not slow"

# Verbose output
pytest -v

# Stop on first failure
pytest -x
```

### Test Runner Script

```bash
python run_tests.py --help
python run_tests.py --fast
python run_tests.py --app forms
python run_tests.py --coverage
```

### Writing Tests

Use pytest and Factory Boy:

```python
import pytest
from tests.factories import UserFactory, FormFactory


@pytest.mark.django_db
class TestFormModel:
    """Tests for Form model."""
    
    def test_create_form(self):
        """Test creating a basic form."""
        user = UserFactory(role='designer')
        form = FormFactory(owner=user, title='Test Form')
        
        assert form.id is not None
        assert form.title == 'Test Form'
        assert form.owner == user
    
    def test_form_publishing(self):
        """Test form can be published."""
        form = FormFactory(status='draft')
        
        form.status = 'published'
        form.save()
        
        assert form.is_published
```

### Test Categories

Mark tests appropriately:

```python
@pytest.mark.unit
def test_something_fast():
    """Unit test - runs quickly."""
    pass

@pytest.mark.integration
def test_full_workflow():
    """Integration test - tests multiple components."""
    pass

@pytest.mark.slow
def test_large_dataset():
    """Slow test - excluded from fast test runs."""
    pass
```

### Test Coverage

- Minimum coverage requirement: **70%**
- Critical paths should have **90%+** coverage
- Run `pytest --cov=apps --cov-report=html` and check `htmlcov/index.html`

---

## Git Workflow

### Branching Strategy

- `main` — Production-ready code
- `develop` — Integration branch
- `feature/*` — New features
- `bugfix/*` — Bug fixes
- `hotfix/*` — Production hotfixes

### Branch Naming

```
feature/add-user-authentication
bugfix/fix-form-validation
hotfix/security-patch
```

### Commit Messages

Follow conventional commits:

```
type(scope): description

[optional body]

[optional footer]
```

**Types:**
- `feat` — New feature
- `fix` — Bug fix
- `docs` — Documentation
- `style` — Formatting (no code change)
- `refactor` — Code refactoring
- `test` — Adding tests
- `chore` — Maintenance

**Examples:**
```
feat(forms): add drag-and-drop question reordering

Implement SortableJS for drag-drop functionality.
Includes automatic order_index updates on drop.

Closes #123
```

```
fix(auth): handle expired JWT tokens correctly

Previously, expired tokens caused 500 errors.
Now returns 401 with clear error message.
```

---

## Pull Request Process

### Before Submitting

1. **Update from develop:**
   ```bash
   git checkout develop
   git pull origin develop
   git checkout your-branch
   git rebase develop
   ```

2. **Run tests:**
   ```bash
   pytest
   ```

3. **Run linters:**
   ```bash
   flake8 apps/
   black --check apps/
   ```

4. **Update documentation** if needed

### PR Template

```markdown
## Description
Brief description of changes.

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Tests pass locally
- [ ] New tests added
- [ ] Coverage maintained

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-reviewed
- [ ] Documentation updated
- [ ] No new warnings
```

### Review Process

1. Create PR against `develop` branch
2. Ensure CI checks pass
3. Request review from maintainers
4. Address feedback
5. Squash commits if requested
6. Maintainer merges

---

## Documentation

### Code Documentation

- All modules need docstrings
- All public functions/methods need docstrings
- Use PHPDoc-style `@param`, `@return`, `@raises`

### API Documentation

API docs are auto-generated from:
- DRF serializers
- View docstrings
- drf-spectacular annotations

```python
from drf_spectacular.utils import extend_schema

class FormViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing forms.
    
    list: List all forms accessible to the user.
    create: Create a new form.
    retrieve: Get form details.
    """
    
    @extend_schema(
        summary="Publish a form",
        description="Change form status to published",
        responses={200: FormSerializer}
    )
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """Publish a draft form."""
        pass
```

### Updating Docs

- README.md — Project overview
- docs/prd.md — Product requirements
- docs/deployment.md — Deployment guide
- docs/api.md — API reference

---

## Questions?

- Open a GitHub issue for bugs/features
- Check existing issues before creating new ones
- Be respectful and constructive

Thank you for contributing! 🎉
