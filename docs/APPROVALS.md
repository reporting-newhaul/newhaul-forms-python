# Approval Workflows
<!-- Updated: 2026-01-11 -->

Multi-step approval chains for form submissions.

---

## Features

| Feature | Description |
|---------|-------------|
| **Multi-Step** | Sequential approval chain |
| **Approver Types** | User, role, form owner, manager |
| **Timeout** | Auto-escalation after hours |
| **Rejection** | Return to step or cancel |
| **Comments** | Approve/reject with notes |
| **Notifications** | Email at each step |

---

## Configuration

**Location:** Form Settings → Approval Workflow

### Workflow Settings

| Setting | Description |
|---------|-------------|
| `name` | Workflow name |
| `is_active` | Enable/disable workflow |
| `require_all_steps` | Must complete all steps in order |
| `allow_self_approval` | Submitter can approve own submission |
| `notify_on_submit` | Email when workflow starts |
| `notify_on_complete` | Email when workflow ends |

### Step Settings

| Setting | Description |
|---------|-------------|
| `order` | Step sequence (1, 2, 3...) |
| `name` | Step name (e.g., "Manager Review") |
| `approver_type` | How approvers determined |
| `approvers` | User IDs (if type = user) |
| `role` | Role name (if type = role) |
| `timeout_hours` | Hours before escalation (0 = none) |
| `can_reject` | Allow rejection at this step |
| `rejection_returns_to` | Step to return on reject (null = cancel) |
| `require_comment` | Comment required |

---

## Approver Types

| Type | Description |
|------|-------------|
| `user` | Specific user IDs |
| `role` | All users with role |
| `form_owner` | Form creator |
| `manager` | Submitter's manager |

---

## Workflow Status

| Status | Description |
|--------|-------------|
| `pending` | Awaiting approval |
| `approved` | All steps approved |
| `rejected` | Rejected (workflow ended) |
| `escalated` | Timed out, escalated |
| `cancelled` | Manually cancelled |

---

## Example Workflow

```
Form: Purchase Request

Step 1: Manager Approval
├── Approver: Submitter's manager
├── Timeout: 24 hours
├── Can reject: Yes → returns to submitter

Step 2: Finance Review
├── Approver: Role = "finance"
├── Timeout: 48 hours
├── Can reject: Yes → returns to Step 1

Step 3: Director Sign-off (if amount > $5000)
├── Approver: Specific users [1, 5]
├── Timeout: 72 hours
├── Can reject: Yes → cancels workflow
```

---

## API Endpoints

### Approval Actions

```
GET  /api/approvals/pending/           # Pending for current user
POST /api/approvals/{id}/approve/      # Approve step
POST /api/approvals/{id}/reject/       # Reject step
```

### Workflow Management

```
GET  /api/forms/{id}/approval-workflow/       # Get workflow config
PUT  /api/forms/{id}/approval-workflow/       # Update workflow
GET  /api/responses/{id}/approval-status/     # Response approval status
```

---

## Request/Response

### Approve

```bash
POST /api/approvals/123/approve/
{
  "comment": "Approved - within budget"
}
```

### Reject

```bash
POST /api/approvals/123/reject/
{
  "comment": "Exceeds quarterly budget"
}
```

---

## Email Notifications

| Event | Recipients |
|-------|------------|
| Workflow starts | First step approvers |
| Step approved | Next step approvers |
| Step rejected | Previous step approvers or submitter |
| Workflow complete | Form owner + submitter |

---

## Data Model

```
ApprovalWorkflow (1:1 with Form)
└── ApprovalStep[] (ordered steps)

ApprovalRequest (1:1 with FormResponse)
├── current_step
├── status
└── StepAction[] (approval history)
```

---

## Creating Approval Request

```python
from apps.approvals.models import create_approval_request

# After form submission
request = create_approval_request(response)
# Returns ApprovalRequest or None (if no workflow)
```

---

## Files

```
backend/apps/approvals/
├── models.py       # Workflow, Step, Request, StepAction
├── serializers.py  # API serializers
├── views.py        # ApprovalViewSet
└── urls.py         # URL routing
```
