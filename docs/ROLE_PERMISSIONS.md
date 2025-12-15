# Role-Based Permissions Guide

**Date:** 2025-12-08

## Overview

The Form Builder implements four distinct user roles with specific permissions as defined in the PRD. This document clarifies what each role can and cannot do.

---

## User Roles

### 1. Admin
**Full system access**

**Can:**
- ✅ Manage all users (create, edit, delete, activate/deactivate)
- ✅ Access system settings
- ✅ Create, edit, and delete any form
- ✅ View all forms and responses
- ✅ Manage data sources
- ✅ View analytics for all forms
- ✅ Configure system-wide settings
- ✅ Manage form sharing and permissions

**Cannot:**
- ❌ No restrictions (full access)

**Navigation:**
- Dashboard
- Forms
- Analytics
- **Users** (admin only)
- **Settings** (admin only)

---

### 2. Form Designer
**Create and manage forms**

**Can:**
- ✅ Create new forms
- ✅ Edit forms they own
- ✅ Edit forms shared with them (with edit permission)
- ✅ View forms they own or have access to
- ✅ View and manage responses for their forms
- ✅ Share their forms with other users
- ✅ View analytics for their forms
- ✅ Delete their own forms
- ✅ Configure form settings (access type, notifications, etc.)

**Cannot:**
- ❌ Access forms not owned or shared with them
- ❌ Manage users
- ❌ Access system settings
- ❌ View other designers' forms unless shared

**Navigation:**
- Dashboard
- Forms (own + shared)
- Analytics (own forms)

---

### 3. Viewer
**Read-only access to shared content**

**Can:**
- ✅ View forms shared with them (read-only)
- ✅ View responses for shared forms (read-only)
- ✅ View analytics for shared forms (read-only)
- ✅ Export data from shared forms
- ✅ Access dashboard with limited stats

**Cannot:**
- ❌ Create forms
- ❌ Edit forms
- ❌ Delete forms or responses
- ❌ Manage form settings
- ❌ Share forms with others
- ❌ Manage users
- ❌ Access system settings
- ❌ Submit responses as a responder

**Navigation:**
- Dashboard (with viewer notice)
- Shared Forms (read-only)
- Analytics (shared forms only)

**UI Behavior:**
- "New Form" button is hidden
- Form actions (edit, delete) are disabled
- All views are read-only

---

### 4. Responder
**Complete and submit forms**

**Can:**
- ✅ Complete public forms
- ✅ Complete internal forms (if authenticated)
- ✅ Complete restricted forms (if explicitly shared)
- ✅ Save draft responses
- ✅ Submit responses
- ✅ View their own submitted responses (if enabled by form owner)

**Cannot:**
- ❌ Create forms
- ❌ Edit forms
- ❌ View form builder interface
- ❌ Access analytics
- ❌ View other users' responses
- ❌ Manage users
- ❌ Access system settings

**Navigation:**
- Dashboard (with responder notice)
- No form management access

**UI Behavior:**
- "New Form" button is hidden
- Forms menu is hidden
- Analytics menu is hidden
- Only dashboard visible (can access forms via public links)

---

## Access Control Implementation

### UI Level
- Navigation items conditionally shown based on role
- Action buttons (New Form, Edit, Delete) hidden for unauthorized roles
- Role-specific info banners on dashboard
- Graceful redirects with error messages

### Backend Level
- View decorators check user role
- API permissions enforce role-based access
- Object-level permissions for forms (ownership + sharing)
- Graceful error messages via Django messages framework

---

## Form Sharing Permissions

When a form is shared with a user, two permission levels are available:

### View Permission
- Can view the form structure
- Can view responses
- Can view analytics
- Cannot edit anything

### Edit Permission
- All view permissions, plus:
- Can edit form structure
- Can modify form settings
- Cannot delete the form (owner only)

**Viewer Role Note:** Viewers can only have "view" permission on shared forms (read-only by definition).

---

## Error Handling

### Non-Admin Accessing Admin Pages
- **Redirected to:** Dashboard
- **Message:** "Admin access required. You do not have permission to access [feature]."

### Viewer/Responder Trying to Create Form
- **Redirected to:** Dashboard
- **Message:** "Only Admins and Designers can create forms."

### Viewer Trying to Edit Form
- **Redirected to:** Dashboard
- **Message:** "You do not have permission to edit forms. Viewers have read-only access."

### Designer Accessing Non-Owned Form
- **Redirected to:** Forms list
- **Message:** "You do not have edit access to this form."

---

## Testing Role Permissions

### Test as Admin:
1. Should see all navigation items
2. Should access Users and Settings pages
3. Should create/edit/delete any form

### Test as Designer:
1. Should see Forms and Analytics
2. Should NOT see Users or Settings
3. Should create new forms
4. Should only see own forms + shared forms

### Test as Viewer:
1. Should see Dashboard, Shared Forms, Analytics
2. Should NOT see "New Form" button
3. Should NOT be able to edit any form
4. Should see info banner explaining read-only access
5. Attempting to access `/forms/new/` redirects to dashboard

### Test as Responder:
1. Should only see Dashboard
2. Should NOT see Forms or Analytics menus
3. Should NOT see "New Form" button
4. Should see info banner about completing forms
5. Can access forms via public URLs only

---

## Migration Notes

**Existing users:** If you have existing users, ensure they have appropriate roles assigned:
- System administrators → `admin`
- Form creators → `designer`
- Report viewers → `viewer`
- Form completers → `responder`

**Default role:** New users created via registration (if enabled) default to `responder` role.

---

## Summary Table

| Feature | Admin | Designer | Viewer | Responder |
|---------|-------|----------|--------|-----------|
| Create Forms | ✅ | ✅ | ❌ | ❌ |
| Edit Own Forms | ✅ | ✅ | ❌ | ❌ |
| Edit Shared Forms | ✅ | ✅ (edit perm) | ❌ | ❌ |
| View Shared Forms | ✅ | ✅ | ✅ | ❌ |
| Delete Forms | ✅ | ✅ (own only) | ❌ | ❌ |
| View Responses | ✅ | ✅ (own forms) | ✅ (shared) | ❌ |
| Submit Forms | ✅ | ✅ | ❌ | ✅ |
| View Analytics | ✅ | ✅ (own forms) | ✅ (shared) | ❌ |
| Manage Users | ✅ | ❌ | ❌ | ❌ |
| System Settings | ✅ | ❌ | ❌ | ❌ |
| Share Forms | ✅ | ✅ (own forms) | ❌ | ❌ |
