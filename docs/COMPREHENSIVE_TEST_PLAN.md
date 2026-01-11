# Form Builder - Comprehensive Manual Test Plan
**Date:** 2025-12-08  
**Version:** 1.0  
**Test Environment:** Development (http://127.0.0.1:8000)

---

## 🎯 Testing Progress

**Overall Progress: 119 / 156 tests completed (76.3%)**

| Phase | Status | Progress |
|-------|--------|----------|
| ✅ **Phase 1: Core Foundation** | COMPLETE | 8/8 (100%) |
| ✅ **Phase 2: Form CRUD** | COMPLETE | 18/18 (100%) |
| ✅ **Phase 3: Form Builder UI** | COMPLETE | 12/12 (100%) |
| ✅ **Phase 4: Form Rendering** | COMPLETE | 20/20 (100%) |
| ✅ **Phase 5: Response Collection** | COMPLETE | 25/25 (100%) |
| ✅ **Phase 6: Advanced Features** | COMPLETE | 16/16 (100%) |
| ✅ **Phase 7: Response Management** | COMPLETE | 13/13 (100%) |
| ⬜ Phase 7b: Analytics | Not Started | 0/6 (0%) |
| 🔄 **Phase 8: Polish & Deployment** | IN PROGRESS | 7/20 (35%) |
| ⬜ Integration Tests | Not Started | 0/12 (0%) |
| ⬜ Deployment Tests | Not Started | 0/6 (0%) |

**Last Updated:** Phase 8 notifications & webhooks completed - 2026-01-08

---

## 📋 Test Overview

This document provides comprehensive manual testing instructions for all 8 implementation phases of the Form Builder project. Each phase includes detailed step-by-step tests to verify functionality.

**Test Status Legend:**
- ⬜ Not Started
- ✅ Pass
- ❌ Fail
- ⚠️ Partial/Issue Found

---

## Pre-Testing Setup

### Environment Check
```bash
cd backend
.\venv\Scripts\activate
python manage.py runserver
```

### Test User Accounts
Create these test users if they don't exist:

| Username | Password | Role | Purpose |
|----------|----------|------|---------|
| admin | admin123 | admin | Full system access |
| designer1 | designer123 | designer | Form creation/editing |
| designer2 | designer123 | designer | Form sharing tests |
| viewer1 | viewer123 | viewer | Read-only access |
| responder1 | responder123 | responder | Form submission |

**Create via Django shell:**
```bash
python manage.py createsuperuser --username admin --email admin@test.com
```

---

# Phase 1: Core Foundation

## ✅ Test 1.1: User Authentication - Session Login
**Status:** ✅ **PASSED**

### Steps:
1. Navigate to `http://127.0.0.1:8000/login/`
2. Enter credentials:
   - Username: `admin`
   - Password: `admin123`
3. Click "Sign in"

### Expected Results:
- ✅ Login successful, redirects to dashboard `/`
- ✅ User name displayed in UI
- ✅ Session cookie created (check browser DevTools → Application → Cookies)

---

## ✅ Test 1.2: User Authentication - JWT Login
**Status:** ✅ **PASSED**

### Steps:
1. Open browser DevTools → Network tab
2. Navigate to `http://127.0.0.1:8000/login/`
3. Enter credentials and login
4. Check Network tab for `/api/auth/login/?auth_type=jwt` request

### Expected Results:
- ✅ Response contains `access_token` and `refresh_token`
- ✅ Tokens stored in localStorage (DevTools → Application → Local Storage)
- ✅ Subsequent API calls include `Authorization: Bearer <token>` header

---

## ✅ Test 1.3: Logout Functionality
**Status:** ✅ **PASSED**

### Steps:
1. Login as any user
2. Click user menu (top-right corner)
3. Click "Logout"

### Expected Results:
- ✅ Redirects to `/login/`
- ✅ Session cleared (no cookies)
- ✅ Tokens removed from localStorage
- ✅ Cannot access protected pages without re-login

---

## ✅ Test 1.4: Role-Based Permissions - Admin
**Status:** ✅ **PASSED**

### Steps:
1. Login as `admin`
2. Check available menu items
3. Navigate to `/admin/` (Django admin)

### Expected Results:
- ✅ Can access all menu items (Dashboard, Forms, Analytics, Settings)
- ✅ Can access Django admin panel
- ✅ Can view all users and forms

---

## ✅ Test 1.5: Role-Based Permissions - Designer
**Status:** ✅ **PASSED**

### Steps:
1. Login as `designer1`
2. Navigate to `/forms/`
3. Try to access `/admin/`

### Expected Results:
- ✅ Can create and edit own forms
- ✅ Cannot access Django admin panel (redirects or 403 error)
- ✅ Only sees own forms in forms list

---

## ✅ Test 1.6: Role-Based Permissions - Viewer
**Status:** ✅ **PASSED**

### Steps:
1. Login as `viewer1`
2. Navigate to `/forms/`
3. Try to create a new form

### Expected Results:
- ✅ Can view shared forms
- ✅ Cannot create new forms
- ✅ Cannot edit forms (read-only access)

---

## ✅ Test 1.7: Protected Route Redirection
**Status:** ✅ **PASSED**

### Steps:
1. Logout completely
2. Navigate directly to `http://127.0.0.1:8000/forms/`
3. Note the URL after redirect
4. Login successfully

### Expected Results:
- ✅ Redirects to `/login/?next=/forms/`
- ✅ After login, returns to `/forms/` (not dashboard)
- ✅ "next" parameter preserved in URL

---

## ✅ Test 1.8: API Documentation Access
**Status:** ✅ **PASSED**

### Steps:
1. Login as any user
2. Navigate to `http://127.0.0.1:8000/api/docs/`
3. Expand any endpoint (e.g., `/api/forms/`)
4. Click "Try it out"

### Expected Results:
- ✅ Swagger UI loads correctly
- ✅ All endpoints listed and organized
- ✅ Can test endpoints with authentication
- ✅ Response examples displayed

---

## 📊 Phase 1 Summary

**Status:** ✅ **COMPLETE**  
**Tests Passed:** 8/8 (100%)  
**Date Completed:** 2025-12-08

### What Was Tested:
- ✅ Session-based authentication
- ✅ JWT token authentication
- ✅ Logout functionality with token cleanup
- ✅ Admin role permissions and Django admin access
- ✅ Designer role permissions and form access
- ✅ Viewer role (read-only) permissions
- ✅ Protected route redirection with "next" parameter
- ✅ API documentation (Swagger UI) access

### Key Findings:
- All authentication mechanisms working correctly
- Role-based access control properly enforced
- Post-login redirect functionality implemented and tested
- JWT tokens properly stored in localStorage
- API documentation accessible and functional

### Issues Fixed During Testing:
- Fixed role-based permissions for different user types
- Implemented "next" parameter redirect after login
- Verified session and JWT authentication both work

### Ready for Phase 2: ✅
All core authentication and authorization features verified. System ready for form creation and management testing.

---

# Phase 2: Form CRUD Operations

## ✅ Test 2.1: Create New Form
**Status:** ✅ **PASSED**

### Steps:
1. Login as `designer1`
2. Navigate to `/forms/`
3. Click "Create New Form" button
4. Fill in form details:
   - Title: "Customer Satisfaction Survey"
   - Description: "Monthly feedback form"
   - Mode: "Traditional"
5. Click "Save" or observe auto-save

### Expected Results:
- ✅ Form created successfully
- ✅ Auto-save indicator shows "Saved"
- ✅ Form appears in forms list
- ✅ Unique slug generated automatically
- ✅ Form status is "draft"

---

## ✅ Test 2.2: Edit Form Properties
**Status:** ✅ **PASSED**

### Steps:
1. Open the form created in Test 2.1
2. Change title to "Customer Feedback Survey"
3. Change mode to "Conversational"
4. Click "Preview" button to toggle preview on
5. Observe the preview changes
6. Switch back to "Traditional" mode
7. Observe preview updates again
8. Wait for auto-save

### Expected Results:
- ✅ Changes saved automatically (watch save indicator)
- ✅ Title updates in forms list
- ✅ Mode change reflected in preview:
  - **Traditional**: Shows all sections and questions at once
  - **Conversational**: Shows one question at a time with Next/Back buttons and progress bar
  - **Hybrid**: Shows mode indicator for each section with preview of first 2 questions
- ✅ Preview only shows when "Preview" button is toggled (not visible by default)
- ✅ Preview mode indicator displays current mode at top

**Note:** Issues fixed during testing:
- ✅ Fixed preview showing at bottom even when not selected
- ✅ Implemented mode-specific preview rendering (Traditional/Conversational/Hybrid)
- ✅ Added visual mode indicator in preview
- ✅ Added smooth transitions for preview toggle

---

## ✅ Test 2.3: Create Form Section
**Status:** ⬜

### Steps:
1. In form builder, click "Add Section"
2. Section is added with default title "Section 1"
3. Click on the section title to edit it
4. Change title to: "Personal Information"
5. Click in the description textarea below the title
6. Enter description: "Tell us about yourself"
7. Click outside to save (auto-save)
8. For Hybrid mode forms, select mode from dropdown

### Expected Results:
- ✅ Section created and appears in builder
- ✅ Section shows correct title
- ✅ Section description is visible and editable below title
- ✅ Description field auto-expands to fit content
- ✅ Description shows in preview mode
- ✅ Changes auto-save on blur
- ✅ Can add questions to section

**Note:** Section description field is located directly below the section title in the section header (gray area).

---

## ✅ Test 2.4: Reorder Sections
**Status:** ✅ **PASSED**

### Steps:
1. Create at least 3 sections:
   - Section 1: "Personal Info"
   - Section 2: "Preferences"
   - Section 3: "Feedback"
2. Drag Section 3 to the top by clicking and dragging the section header (gray area)
3. Release mouse - order updates visually
4. Wait for auto-save indicator to show "Saved"
5. Refresh page (F5)

### Expected Results:
- ✅ Sections reorder visually during drag
- ✅ Drop zones highlight appropriately
- ✅ Auto-save triggers after drop
- ✅ No errors in console
- ✅ Order persists after save: Feedback, Personal Info, Preferences
- ✅ Order maintained after page refresh

**Note:** Fixed issue where reordering caused database unique constraint violations. Now uses dedicated reorder endpoint.

---

## ✅ Test 2.5: Add Questions - Text Short
**Status:** ✅ **PASSED**

### Steps:
1. Inside first section, click "Add Question"
2. Select "Short Text" type
3. Configure:
   - Label: "What is your full name?"
   - Required: Yes
   - Placeholder: "Enter your name"
4. Save question

### Expected Results:
- ✅ Question created successfully
- ✅ Red asterisk (*) shows for required field
- ✅ Placeholder text displayed
- ✅ Question appears in section

---

## ✅ Test 2.6: Add Questions - Multiple Choice (Radio)
**Status:** ✅ **PASSED**

### Steps:
1. Add new question of type "Radio"
2. Configure:
   - Label: "How satisfied are you?"
   - Options:
     - Very Satisfied
     - Satisfied
     - Neutral
     - Dissatisfied
     - Very Dissatisfied
   - Required: Yes

### Expected Results:
- ✅ All options displayed
- ✅ Can add/remove/reorder options
- ✅ Radio buttons render correctly in preview

---

## ✅ Test 2.7: Add Questions - Dropdown
**Status:** ✅ **PASSED**

### Steps:
1. Add new question of type "Dropdown"
2. Configure:
   - Label: "Which product did you purchase?"
   - Options:
     - Product A
     - Product B
     - Product C
   - Required: Yes

### Expected Results:
- ✅ Dropdown renders correctly
- ✅ All options selectable
- ✅ Shows placeholder when empty

---

## ✅ Test 2.8: Add Questions - Checkbox (Multiple Select)
**Status:** ✅ **PASSED**

### Steps:
1. Add new question of type "Checkbox"
2. Configure:
   - Label: "Which features do you use? (Select all that apply)"
   - Options:
     - Feature 1
     - Feature 2
     - Feature 3
     - Feature 4

### Expected Results:
- ✅ Multiple selections allowed
- ✅ All options have checkboxes
- ✅ Can select/deselect any combination

---

## ✅ Test 2.9: Add Questions - File Upload
**Status:** ✅ **PASSED**

### Steps:
1. Add new question of type "File Upload"
2. Configure:
   - Label: "Upload proof of purchase"
   - Max file size: 5MB
   - Allowed types: jpg, png, pdf
   - Required: No

### Expected Results:
- ✅ File upload button displayed
- ✅ Configuration saved
- ✅ File type restrictions apply (tested in Phase 5)

---

## ✅ Test 2.10: Reorder Questions
**Status:** ✅ **PASSED**

### Steps:
1. Create 4-5 questions in a section
2. Drag last question to first position
3. Save and refresh

### Expected Results:
- ✅ Questions reorder during drag
- ✅ Drop zones highlight appropriately
- ✅ Order persists after save

---

## ✅ Test 2.11: Delete Question
**Status:** ✅ **PASSED**

### Steps:
1. Click delete icon (trash) on a question
2. Confirm deletion in modal
3. Save form

### Expected Results:
- ✅ Confirmation dialog appears
- ✅ Question removed from UI
- ✅ Deletion persists after save

---

## ✅ Test 2.12: Delete Section
**Status:** ✅ **PASSED**

### Steps:
1. Create section with 2-3 questions
2. Click delete on section
3. Confirm deletion

### Expected Results:
- ✅ Warning if section has questions
- ✅ Section and all questions deleted
- ✅ Cannot undo (or undo available - test that)

---

## ✅ Test 2.13: Duplicate Form
**Status:** ✅ **PASSED**

### Steps:
1. From forms list, click "..." menu on a form
2. Click "Duplicate"
3. Check forms list

### Expected Results:
- ✅ New form created with "(Copy)" suffix
- ✅ All sections and questions copied
- ✅ New form is in "draft" status
- ✅ New unique slug generated

---

## ✅ Test 2.14: Form Sharing - Add User 
**Status:** ✅ **PASSED**

### Steps:
1. Login as `designer1`
2. Open a form, click "Share" button
3. Add `designer2` with "Edit" permission
4. Logout and login as `designer2`
5. Check forms list

### Expected Results:
- ✅ Can search/select users to share with
- ✅ Can choose "View" or "Edit" permission
- ✅ `designer2` sees shared form in list
- ✅ `designer2` can edit if given permission

---

## ✅ Test 2.15: Form Sharing - View Only
**Status:** ✅ **PASSED**

### Steps:
1. Login as `designer1`
2. Share form with `viewer1` with "View" permission
3. Logout and login as `viewer1`
4. Open shared form

### Expected Results:
- ✅ `viewer1` sees form in list
- ✅ Can view form builder (read-only)
- ✅ Cannot edit questions
- ✅ No "Save" or "Publish" buttons visible

---

## ✅ Test 2.16: Form Sharing - Remove Access
**Status:** ⬜

### Steps:
1. Login as form owner
2. Open form sharing settings
3. Remove `designer2` from shared users
4. Logout and login as `designer2`

### Expected Results:
- ✅ User removed from share list
- ✅ `designer2` no longer sees form
- ✅ Cannot access form via direct URL

---

## ✅ Test 2.17: Form Versioning - Undo
**Status:** ✅ **PASSED**

### Steps:
1. In form builder, make a change (add question)
2. Wait for auto-save
3. Make another change (add second question)
4. Click "Undo" button (Ctrl+Z)

### Expected Results:
- ✅ Second question removed
- ✅ First question remains
- ✅ Undo button disabled when at oldest version
- ✅ Version indicator shows version number

---

## ✅ Test 2.18: Form Versioning - Redo
**Status:** ✅ **PASSED**

### Steps:
1. After Test 2.17, click "Redo" button (Ctrl+Y)

### Expected Results:
- ✅ Second question restored
- ✅ Redo button disabled when at latest version
- ✅ Can undo again after redo

---

## 📊 Phase 2 Summary - COMPLETE ✅

**Tests Passed:** 18/18 (100%)  
**Date Completed:** 2025-12-08

### What Was Tested:
- ✅ Form creation with auto-save functionality
- ✅ Form property editing (title, description, mode)
- ✅ Section creation with title and description fields
- ✅ Section reordering with pure Alpine.js drag-and-drop
- ✅ Question creation (text, radio, dropdown, checkbox, file upload)
- ✅ Question reordering within and across sections
- ✅ Question deletion with backend persistence
- ✅ Section deletion with backend persistence
- ✅ Form duplication with unique slug generation
- ✅ Form sharing with view and edit permissions
- ✅ User search autocomplete (by name, email, username)
- ✅ Share access removal
- ✅ Form versioning with undo/redo functionality
- ✅ Preview modes (Traditional, Conversational, Hybrid)
- ✅ Options persistence for choice questions
- ✅ File upload field configuration
- ✅ Help text display in preview modes
- ✅ Card and table view toggle for forms list

### Key Findings:
- All CRUD operations working correctly
- Pure Alpine.js drag-and-drop provides smooth, conflict-free reordering
- Question drag-to-insert allows dropping questions at specific positions
- Auto-save triggers appropriately on all form changes
- Form sharing with autocomplete provides excellent UX
- Permission-based UI hides unavailable actions for different user roles
- Admin users have full access to all forms regardless of ownership

### Issues Fixed During Testing:
- Fixed preview mode not visually updating when mode changed
- Fixed sections/questions reordering but not visually updating until refresh (replaced Sortable.js with pure Alpine.js)
- Fixed section drag showing duplicate sections during drag
- Added visual gap animation to show drop target clearly
- Fixed question drag moving entire section instead of individual question
- Fixed deleted questions reappearing on page reload
- Fixed empty section drop zone not accepting drops
- Fixed help text not showing in preview modes
- Fixed file upload field only showing text without input element
- Fixed options for radio/checkbox/dropdown not persisting on refresh
- Fixed form sharing not available in GUI (added to settings and form list)
- Implemented user search autocomplete for sharing
- Added Analytics link to form card footer
- Implemented permission-based visibility for share functionality
- Added admin privileges (staff/superuser get full access to all forms)
- Implemented card/table view toggle with localStorage persistence

### Ready for Phase 3: ✅
All form CRUD operations and sharing features verified. Form builder foundation is solid and ready for advanced UI features testing.

---

# Phase 3: Form Builder UI

## ✅ Test 3.1: Question Palette - Drag and Drop
**Status:** ✅ **PASSED**

### Steps:
1. Open form builder
2. From left sidebar, drag "Short Text" type
3. Drop into a section
4. Drag "Email" type and drop

### Expected Results:
- ✅ Question palette visible on left
- ✅ All 18 question types listed
- ✅ Drag preview shows while dragging
- ✅ Drop zones highlight on hover
- ✅ Questions added where dropped

---

## ✅ Test 3.2: Question Configuration Panel
**Status:** ✅ **PASSED**

### Steps:
1. Click on any question in builder
2. Configuration panel opens on right
3. Modify settings:
   - Change label
   - Toggle required
   - Add placeholder
   - Add help text

### Expected Results:
- ✅ Panel slides in from right
- ✅ All settings for question type shown
- ✅ Changes apply in real-time
- ✅ Panel persists until closed or other question clicked

---

## ✅ Test 3.3: Section Management Panel
**Status:** ⬜

### Steps:
1. Click on a section header
2. Edit section properties:
   - Title
   - Description
   - Mode (Traditional/Conversational)
   - Visibility

### Expected Results:
- ✅ Section settings panel opens
- ✅ Can toggle section mode
- ✅ Changes reflected immediately
- ✅ Can hide/show entire section

---

## ✅ Test 3.4: Form Settings Modal
**Status:** ✅ **PASSED**

### Steps:
1. Click "Settings" button in header
2. Configure form settings:
   - Status (Draft/Published/Archived)
   - Access Type (Public/Internal/Restricted)
   - Start/End dates
   - Submission limit

### Expected Results:
- ✅ Settings modal opens
- ✅ All options available and functional
- ✅ Date pickers work correctly
- ✅ Changes saved when "Save" clicked

---

## ✅ Test 3.5: Publish and Unpublish Form
**Status:** ✅ **PASSED**

### Steps:

#### Part A: Publish from Header Button
1. Open a draft form in builder
2. Verify header button shows "Publish" (blue)
3. Click "Publish" button
4. Verify success toast appears

#### Part B: Unpublish from Header Button
1. With published form, verify button shows "Unpublish" (red)
2. Click "Unpublish" button
3. Verify success toast appears

#### Part C: Publish from Settings Modal
1. Open a draft form
2. Click "Settings" button
3. Scroll to "Publishing Status" section
4. Verify shows draft status (gray dot)
5. Click "Publish Form" button
6. Verify modal closes

#### Part D: Unpublish from Settings Modal
1. With published form, click "Settings"
2. Scroll to "Publishing Status" section
3. Verify shows published status (green dot)
4. Click "Unpublish Form" button
5. Verify modal closes

### Expected Results:
- ✅ Draft form shows blue "Publish" button in header
- ✅ Published form shows red "Unpublish" button in header (warning color)
- ✅ Clicking publish changes status to published
- ✅ Clicking unpublish changes status to draft
- ✅ Toast notifications appear: "Form published successfully!" / "Form unpublished successfully!"
- ✅ Settings modal shows correct status with visual indicator (green/gray dot)
- ✅ Settings modal has red "Unpublish Form" button for published forms
- ✅ Both header and settings modal methods work correctly
- ✅ Status persists after page refresh

**Note:** Publishing status determines if form is live and accepting responses. Unpublishing returns form to draft mode without deleting data.

---

## ✅ Test 3.6: Theme Editor - Colors
**Status:** ✅ **PASSED**

### Steps:
1. Click "Theme" button in header
2. Theme editor modal opens
3. Change colors:
   - Primary color
   - Background color
   - Text color
4. Observe preview update

### Expected Results:
- ✅ Color pickers functional
- ✅ Preview updates in real-time
- ✅ Can use preset themes or custom
- ✅ Colors apply to form preview

---

## ✅ Test 3.7: Theme Editor - Fonts
**Status:** ✅ **PASSED**

### Steps:
1. In theme editor, go to "Fonts" tab
2. Change font family:
   - Heading font
   - Body font
3. Adjust font sizes

### Expected Results:
- ✅ Font dropdown shows available fonts
- ✅ Preview text updates immediately
- ✅ Can set different fonts for headings/body
- ✅ Font sizes adjustable via slider/input

---

## ✅ Test 3.8: Theme Editor - Background
**Status:** ✅ **PASSED**

### Steps:
1. In theme editor, go to "Background" tab
2. Options:
   - Solid color
   - Upload background image
   - Background video URL
3. Test each option

### Expected Results:
- ✅ Can upload image (jpg, png)
- ✅ Can enter video URL (YouTube, Vimeo)
- ✅ Preview shows background
- ✅ Can adjust opacity/overlay

---

## ✅ Test 3.9: Theme Editor - Presets
**Status:** ✅ **PASSED**

### Steps:
1. In theme editor, view "Presets" tab
2. Select a preset theme (e.g., "Modern Blue", "Dark Mode")
3. Customize preset
4. Save as new preset

### Expected Results:
- ✅ Multiple presets available
- ✅ One-click apply preset
- ✅ Can customize after applying
- ✅ Can save custom presets

---

## ✅ Test 3.10: Live Preview Toggle
**Status:** ✅ **PASSED**

### Steps:
1. Click "Preview" button in header
2. Preview panel opens on right
3. Make changes in builder
4. Observe preview updates

### Expected Results:
- ✅ Preview panel shows form as respondents see it
- ✅ Updates in real-time as you build
- ✅ Can toggle between Traditional/Conversational preview
- ✅ Can close preview to see more builder space

---

## ✅ Test 3.11: Responsive Preview
**Status:** ✅ **PASSED**

### Steps:
1. Open preview panel
2. Toggle device views:
   - Desktop
   - Tablet
   - Mobile
3. Observe layout changes

### Expected Results:
- ✅ Preview adjusts width for each device
- ✅ Layout responsive (single column on mobile)
- ✅ All elements visible and functional
- ✅ Touch-friendly on mobile preview

---

## ✅ Test 3.12: Auto-Save Indicator
**Status:** ✅ **PASSED**

### Steps:
1. Make any change in builder
2. Watch save indicator in header
3. Wait for save to complete

### Expected Results:
- ✅ Shows "Saving..." during save
- ✅ Shows "Saved" with checkmark when complete
- ✅ Shows "Error saving" if API fails
- ✅ Auto-saves every 3-5 seconds after changes

---

## ✅ Test 3.13: Keyboard Shortcuts
**Status:** ✅ **PASSED**

### Steps:
1. In form builder, test shortcuts:
   - `Ctrl+Z` - Undo
   - `Ctrl+Y` - Redo
   - `Ctrl+S` - Force save
   - `Escape` - Close panels/modals

### Expected Results:
- ✅ All shortcuts work as expected
- ✅ Undo/Redo navigate version history
- ✅ Force save triggers immediate save
- ✅ Escape closes open panels

---

### ✅ Phase 3 Complete!
All Form Builder UI features tested and verified:
- ✅ Question palette with drag-and-drop functionality
- ✅ Question and section configuration panels
- ✅ Form settings modal (status, access control, scheduling)
- ✅ Status management (Draft/Published/Archived) with dropdown UI
- ✅ Theme editor (colors, fonts, backgrounds, presets)
- ✅ Live preview toggle with edit/preview mode switching
- ✅ Auto-save functionality with status indicators
- ✅ Keyboard shortcuts support

**Key Fixes Applied:**
- Fixed archived status not persisting (theme_config field mapping)
- Fixed edit and preview modes showing simultaneously (display control)
- Fixed theme not saving/loading (backend field name mismatch)
- Added status dropdown menu in header for quick status changes
- Enhanced access control for internal/restricted forms

**Ready for Phase 4:** Form builder UI is fully functional and ready for form rendering tests.

---

# Phase 4: Form Rendering
**Status:** ✅ **COMPLETE** (20/20 tests passed)  
**Completed:** 2025-12-22

### Key Fixes Applied:
- ✅ **Signature Pad in Conversational Mode:** Fixed canvas initialization by detecting visible canvas (avoiding hidden x-show containers), ensuring proper dimensions (512x160), and implementing required field validation
- ✅ **Signature Required Validation:** Added special validation for signature fields checking `signaturePads[qId].isEmpty()` instead of answers array
- ✅ **Error Clearing:** Signature pad now clears validation errors when user starts drawing via `onBegin` callback

---

## ✅ Test 4.1: Traditional Mode - Multi-Column Layout
**Status:** ✅

### Steps:
1. Create form in Traditional mode
2. Create section with 6 questions
3. Set some questions to 2-column layout
4. Preview form

### Expected Results:
- ✅ Questions arranged in columns where specified
- ✅ Single column questions take full width
- ✅ Responsive (stacks on mobile)
- ✅ Proper spacing between questions

---

## ✅ Test 4.2: Traditional Mode - Multiple Sections
**Status:** ✅

### Steps:
1. Create form with 3 sections
2. Add questions to each section
3. View public form preview

### Expected Results:
- ✅ All sections visible on one page
- ✅ Section headers clearly separated
- ✅ Can scroll through entire form
- ✅ Submit button at bottom

---

## ✅ Test 4.3: Conversational Mode - One Question at a Time
**Status:** ✅

### Steps:
1. Create form in Conversational mode
2. Add 5 questions
3. Preview form
4. Navigate through questions

### Expected Results:
- ✅ Only one question visible at a time
- ✅ "Next" button appears after answering
- ✅ Smooth transitions between questions
- ✅ Progress bar shows completion

---

## ✅ Test 4.4: Conversational Mode - Welcome Screen
**Status:** ✅

### Steps:
1. In form settings, enable Welcome Screen
2. Configure:
   - Title: "Welcome to our survey!"
   - Description: "This will take 5 minutes"
   - Button text: "Let's start"
3. View public form

### Expected Results:
- ✅ Welcome screen shows before first question
- ✅ Title and description display correctly
- ✅ Custom button text shown
- ✅ Clicking starts form

---

## ✅ Test 4.5: Conversational Mode - Thank You Screen
**Status:** ✅

### Steps:
1. Configure Thank You screen:
   - Title: "Thank you!"
   - Message: "Your feedback is valuable"
   - Show submission details: Yes
2. Submit a form
3. View thank you screen

### Expected Results:
- ✅ Shows after form submission
- ✅ Custom message displayed
- ✅ Shows submission reference number
- ✅ Optional "Submit another" button

---

## ✅ Test 4.6: Hybrid Mode - Mix Sections
**Status:** ✅

### Steps:
1. Create form in Hybrid mode
2. Section 1: Traditional mode (personal info)
3. Section 2: Conversational mode (preferences)
4. Section 3: Traditional mode (feedback)
5. Preview form

### Expected Results:
- ✅ Section 1 shows all questions at once
- ✅ Transitions to conversational for Section 2
- ✅ Section 3 back to traditional
- ✅ Mode switches seamless

---

## ✅ Test 4.7: Progress Indicator - Traditional
**Status:** ✅

### Steps:
1. Create long traditional form (20+ questions)
2. Preview form
3. Answer questions and scroll

### Expected Results:
- ✅ Progress bar at top shows % complete
- ✅ Updates as questions answered
- ✅ Shows section progress (if multi-section)
- ✅ Persists on scroll

---

## ✅ Test 4.8: Progress Indicator - Conversational
**Status:** ✅

### Steps:
1. Create conversational form (10 questions)
2. Preview and navigate through
3. Watch progress bar

### Expected Results:
- ✅ Shows "Question X of Y"
- ✅ Visual progress bar fills
- ✅ Updates with each navigation
- ✅ Accounts for conditional questions

---

## ✅ Test 4.9: Navigation - Back Button
**Status:** ✅

### Steps:
1. In conversational form, answer 3 questions
2. Click "Back" button
3. Change previous answer
4. Continue forward

### Expected Results:
- ✅ Back button visible (except on first question)
- ✅ Returns to previous question
- ✅ Previous answer pre-filled
- ✅ Can modify and continue

---

## ✅ Test 4.10: Client-Side Validation - Required Fields
**Status:** ✅

### Steps:
1. Create form with required text field
2. Preview form
3. Try to submit without filling field
4. Try to click "Next" in conversational mode

### Expected Results:
- ✅ Red border appears on empty required field
- ✅ Error message shows "This field is required"
- ✅ Cannot proceed until filled
- ✅ Error clears when field filled

---

## ✅ Test 4.11: Client-Side Validation - Email Format
**Status:** ✅

### Steps:
1. Add email question
2. Enter invalid emails:
   - "notanemail"
   - "test@"
   - "@test.com"
3. Try to submit

### Expected Results:
- ✅ Shows "Enter a valid email" error
- ✅ Accepts valid emails only
- ✅ Real-time validation as user types
- ✅ Error styling consistent

---

## ✅ Test 4.12: Client-Side Validation - Number Range
**Status:** ✅

### Steps:
1. Add number question with:
   - Min: 1
   - Max: 10
2. Enter invalid numbers (0, 11, 100)

### Expected Results:
- ✅ Shows min/max error messages
- ✅ Prevents submission of invalid values
- ✅ Accepts numbers within range
- ✅ Handles decimal places if configured

---

## ✅ Test 4.13: Question Types - Slider
**Status:** ✅

### Steps:
1. Add slider question (1-10 scale)
2. Configure labels for min/max
3. Preview form

### Expected Results:
- ✅ Slider renders correctly
- ✅ Current value displays
- ✅ Labels show at ends
- ✅ Smooth dragging experience

---

## ✅ Test 4.14: Question Types - Signature
**Status:** ✅

### Steps:
1. Add signature question
2. Mark as required
3. Preview form in Conversational mode
4. Try to proceed without signing (validation should block)
5. Draw signature with mouse
6. Clear and redraw
7. Submit form

### Expected Results:
- ✅ Signature canvas displays with proper dimensions (512x160)
- ✅ Can draw with mouse in all modes (Traditional/Conversational/Hybrid)
- ✅ "Clear" button resets canvas
- ✅ Required validation shows "Please provide your signature" if empty
- ✅ Validation error clears when user starts drawing
- ✅ Signature saved as image (base64 data URL)
- ✅ Works correctly in conversational mode (finds visible canvas among duplicates)

---

## ✅ Test 4.15: Question Types - Geolocation
**Status:** ✅

### Steps:
1. Add geolocation question
2. Preview form
3. Click "Get Current Location"
4. Allow browser location access

### Expected Results:
- ✅ Browser prompts for location permission
- ✅ Lat/Long captured when allowed
- ✅ Error message if denied
- ✅ Can manually enter location if needed

---

## ✅ Test 4.16: Question Types - Matrix/Grid
**Status:** ✅

### Steps:
1. Add matrix question with:
   - Rows: Feature 1, Feature 2, Feature 3
   - Columns: Poor, Fair, Good, Excellent
2. Preview form

### Expected Results:
- ✅ Grid renders correctly
- ✅ One selection per row
- ✅ Clear visual distinction
- ✅ Responsive on mobile (vertical stacking)

---

## ✅ Test 4.17: Content Blocks - Section Header
**Status:** ✅

### Steps:
1. Add "Section Header" content block
2. Configure:
   - Title: "Part 2: Detailed Feedback"
   - Optional divider line
3. Preview

### Expected Results:
- ✅ Header displays prominently
- ✅ Optional divider shows
- ✅ Styled differently than questions
- ✅ Provides visual separation

---

## ✅ Test 4.18: Content Blocks - Image
**Status:** ✅

### Steps:
1. Add "Image" content block
2. Upload/provide image URL
3. Set caption
4. Preview

### Expected Results:
- ✅ Image displays correctly
- ✅ Maintains aspect ratio
- ✅ Caption shows below image
- ✅ Responsive sizing

---

## ✅ Test 4.19: Content Blocks - Video
**Status:** ✅

### Steps:
1. Add "Video" content block
2. Provide YouTube/Vimeo URL
3. Preview form

### Expected Results:
- ✅ Video embeds correctly
- ✅ Responsive iframe
- ✅ Playable in form
- ✅ Doesn't block form submission

---

## ✅ Test 4.20: Content Blocks - HTML
**Status:** ✅

### Steps:
1. Add "HTML" content block
2. Enter custom HTML:
   ```html
   <div class="alert">
     <strong>Important:</strong> Please read carefully.
   </div>
   ```
3. Preview

### Expected Results:
- ✅ HTML renders correctly
- ✅ Styles applied (if provided)
- ✅ Safe rendering (XSS protection)
- ✅ Doesn't break form layout

---

# Phase 5: Response Collection

## ✅ Test 5.1: Form Submission - Traditional Mode
**Status:** ✅

### Steps:
1. Publish a traditional form
2. Navigate to public URL `/f/{slug}`
3. Fill all required fields
4. Click "Submit"

### Expected Results:
- ✅ All fields validated before submission
- ✅ Submit button disabled during submission
- ✅ Success message displayed
- ✅ Redirects to thank you page
- ✅ Response saved in database

---

## ✅ Test 5.2: Form Submission - Conversational Mode
**Status:** ✅

### Steps:
1. Publish a conversational form
2. Navigate through all questions
3. Answer each question
4. Complete form

### Expected Results:
- ✅ Can navigate forward/backward
- ✅ Answers persist when going back
- ✅ Final submit after last question
- ✅ Smooth transitions throughout

---

## ✅ Test 5.3: Draft Response - Manual Save Draft
**Status:** ✅

### Steps:
1. Open a published form
2. Answer 3-5 questions
3. Click "Save Draft" button (next to Submit)
4. Observe success message
5. Close browser tab (don't submit)
6. Return to same form URL
7. Observe resume dialog prompt

### Expected Results:
- ✅ "Save Draft" button visible next to Submit button
- ✅ Shows "Draft saved successfully!" message after clicking
- ✅ Draft saved to localStorage (check DevTools → Application → Local Storage)
- ✅ On return, shows "Resume Your Progress?" dialog
- ✅ Dialog shows when draft was saved (e.g., "Mon, Dec 22, 3:45 PM")
- ✅ Can click "Load Saved Draft" to restore answers
- ✅ Can click "Start Fresh" to begin with empty form

---

## ✅ Test 5.4: Draft Response - Resume Dialog
**Status:** ✅

### Steps:
1. Save a draft (Test 5.3)
2. Close and reopen the form
3. Click "Load Saved Draft"
4. Verify answers are restored
5. Close and reopen again
6. Click "Start Fresh"
7. Verify form is empty

### Expected Results:
- ✅ Resume dialog appears when draft exists
- ✅ "Load Saved Draft" restores all answers
- ✅ Navigation position restored (question index, section index)
- ✅ "Start Fresh" clears the draft
- ✅ After starting fresh, dialog doesn't appear on next load
- ✅ Draft cleared from localStorage on successful form submission

---

## ✅ Test 5.5: File Upload - Single File
**Status:** ✅

### Steps:
1. Form with file upload question
2. Click "Choose File"
3. Select image (< 5MB, jpg/png)
4. Wait for upload

### Expected Results:
- ✅ File picker opens
- ✅ Upload progress shown
- ✅ File name displayed after upload
- ✅ Can remove and re-upload
- ✅ File stored in `/uploads/` directory

---

## ✅ Test 5.6: File Upload - Validation (File Type)
**Status:** ✅

### Steps:
1. File upload question with allowed types: jpg, png
2. Try to upload .exe, .zip, .txt files

### Expected Results:
- ✅ Error: "File type not allowed"
- ✅ Lists allowed types
- ✅ Upload rejected before upload starts
- ✅ Can retry with valid file

---

## ✅ Test 5.7: File Upload - Validation (File Size)
**Status:** ✅

### Steps:
1. File upload with max 5MB
2. Try to upload 10MB file

### Expected Results:
- ✅ Error: "File too large (max 5MB)"
- ✅ Upload rejected immediately
- ✅ No server request made
- ✅ Clear error message

---

## ✅ Test 5.8: File Upload - Multiple Files
**Status:** ✅

### Steps:
1. If supported, enable multiple files
2. Upload 3 images
3. Submit form

### Expected Results:
- ✅ All files uploaded separately
- ✅ Each file shows progress
- ✅ Can remove individual files
- ✅ All files linked to response

---

## ✅ Test 5.9: Server-Side Validation - Required Fields
**Status:** ✅

### Steps:
1. Use browser DevTools to bypass client validation
2. Remove `required` attribute from field
3. Submit form with empty required field

### Expected Results:
- ✅ Server rejects submission (422 status)
- ✅ Error response lists missing fields
- ✅ User sees error message
- ✅ Can correct and resubmit

---

## ✅ Test 5.10: Server-Side Validation - Data Types
**Status:** ✅

### Steps:
1. Using API (Postman/curl), submit form with:
   - String in number field
   - Invalid email format
   - Out-of-range values

### Expected Results:
- ✅ Server validates data types
- ✅ Returns 422 with detailed errors
- ✅ Error messages specific to field
- ✅ No data saved on validation failure

---

## ✅ Test 5.11: Metadata Capture - IP Address
**Status:** ✅

### Steps:
1. Submit a form
2. As admin, view response details
3. Check metadata section

### Expected Results:
- ✅ IP address captured
- ✅ User agent string saved
- ✅ Submission timestamp recorded
- ✅ Device type detected

---

## ✅ Test 5.12: Metadata Capture - Timing
**Status:** ✅

### Steps:
1. Fill form slowly (take 5 minutes)
2. Submit form
3. View response metadata

### Expected Results:
- ✅ Start time recorded
- ✅ End time recorded
- ✅ Total duration calculated
- ✅ Time per question tracked (if configured)

---


## ✅ Test 5.13: Anonymous Submission
**Status:** ✅

### Steps:
1. Logout completely
2. Navigate to public form
3. Fill and submit form

### Expected Results:
- ✅ Can submit without login
- ✅ Response saved with null user
- ✅ Still captures IP/metadata
- ✅ Resume token still works

---

## ✅ Test 5.14: Authenticated Submission
**Status:** ✅

### Steps:
1. Login as `responder1`
2. Navigate to internal form
3. Fill and submit

### Expected Results:
- ✅ User ID linked to response
- ✅ Username shows in response list
- ✅ User can view own submissions
- ✅ Responder role has access

---

## ✅ Test 5.15: Form Status - Closed Form
**Status:** ✅

### Steps:
1. Set form status to "Archived"
2. Try to access public URL

### Expected Results:
- ✅ Shows "Form is closed" message
- ✅ Cannot submit responses
- ✅ Previous responses preserved
- ✅ Elegant closed page displayed

---

## ✅ Test 5.16: Form Status - Scheduled Start Date
**Status:** ✅

### Steps:
1. Set form start date to tomorrow
2. Try to access public URL today

### Expected Results:
- ✅ Shows "Form not yet available"
- ✅ Displays start date
- ✅ Countdown timer (optional)
- ✅ Cannot submit

---

## ✅ Test 5.17: Form Status - Scheduled End Date
**Status:** ✅

### Steps:
1. Set form end date to yesterday
2. Try to access public URL

### Expected Results:
- ✅ Shows "Form has ended"
- ✅ Displays end date
- ✅ Cannot submit new responses
- ✅ Previous responses still accessible to owner

---

## ✅ Test 5.18: Submission Limit - Total Limit
**Status:** ✅

### Steps:
1. Set submission limit to 5
2. Submit 5 responses (different browsers/users)
3. Try to submit 6th response

### Expected Results:
- ✅ First 5 submissions succeed
- ✅ 6th shows "Submission limit reached"
- ✅ Counter visible (optional): "4/5 slots remaining"
- ✅ Cannot submit after limit

---

## ✅ Test 5.19: Submission Limit - Per User
**Status:** ✅

### Steps:
1. Set per-user limit to 1
2. Login as `responder1`, submit form
3. Try to submit again as same user

### Expected Results:
- ✅ First submission succeeds
- ✅ Second shows "You've already submitted"
- ✅ Can view previous submission
- ✅ Cannot submit duplicate

---

## ✅ Test 5.20: Responses persist when fields are deleted from form
**Status:** ✅

### Steps:
1. Fix

### Expected Results:
- ✅ Data persists

---

## ✅ Test 5.21: Response answers display in correct form order
**Status:** ✅

### Steps:
1. Fix

### Expected Results:
- ✅ Correct order

---


## ✅ Test 5.22: Signature displays as image in response view
**Status:** ✅

### Steps:
1. Fix

### Expected Results:
- ✅ Correct view

---

## ✅ Test 5.23: Response editing uses proper input controls
**Status:** ✅

### Steps:
1. Fix

### Expected Results:
- ✅ Correct view

---

## ✅ Test 5.24: Matrix and Input Table editable in response detail
**Status:** ✅

### Steps:
1. Fix

### Expected Results:
- ✅ Correct order

---


## ✅ Test 5.25: Response export to PDF and bulk export (CSV, Excel, JSON)
**Status:** ✅

### Steps:
1. Fix

### Expected Results:
- ✅ Correct order

---

## ✅ Test 5.26: Add response id on table
**Status:** ⬜

### Steps:
1. Fix

### Expected Results:
- ✅ add field

---

# Phase 6: Advanced Features

## ✅ Test 6.1: Dynamic Dropdown - Database Source
**Status:** ✅

### Steps:
1. Create datasource:
   - Type: Database
   - Table: `forms` (or create test table)
   - Value column: `id`
   - Label column: `title`
2. Add dropdown question linked to datasource
3. Preview form

### Expected Results:
- ✅ Datasource configuration saved
- ✅ Dropdown populated with DB data
- ✅ Shows current data from database
- ✅ Updates if DB data changes

---

## ✅ Test 6.2: Dynamic Dropdown - API Source
**Status:** ✅

### Steps:
1. Create datasource:
   - Type: API
   - URL: `https://jsonplaceholder.typicode.com/users`
   - Value path: `id`
   - Label path: `name`
2. Link to dropdown question
3. Preview form

### Expected Results:
- ✅ API called successfully
- ✅ Options populated from response
- ✅ JSONPath parsing works
- ✅ Error handling if API fails

---

## ✅ Test 6.3: Dynamic Dropdown - API Authentication
**Status:** ✅

### Steps:
1. Create API datasource with:
   - Auth type: Bearer Token
   - Token: `test-token-123`
2. Test connection
3. View request headers

### Expected Results:
- ✅ Authorization header added
- ✅ Token sent with request
- ✅ API Key and Basic auth also work
- ✅ Credentials encrypted in storage

---

## ✅ Test 6.4: Cascading Dropdowns - Parent-Child
**Status:** ✅

### Steps:
1. Create "Country" datasource
2. Create "State" datasource with parent_field: `country_id`
3. Add two dropdown questions:
   - Q1: Country (links to Country datasource)
   - Q2: State (links to State datasource, parent: Q1)
4. Preview and test

### Expected Results:
- ✅ Q2 initially empty/disabled
- ✅ Selecting Q1 populates Q2
- ✅ Q2 options filtered by Q1 value
- ✅ Changing Q1 clears Q2
- ✅ Smooth UX during load

---

## ✅ Test 6.5: Datasource Caching
**Status:** ✅

### Steps:
1. Create datasource with 300 second cache TTL
2. Link to dropdown
3. Load form (API called)
4. Refresh page within 5 minutes
5. Check network tab

### Expected Results:
- ✅ First load makes API call
- ✅ Subsequent loads use cache
- ✅ No duplicate API calls
- ✅ Cache expires after TTL
- ✅ Fresh call after expiry

---

## ✅ Test 6.6: Datasource Test Connection
**Status:** ✅

### Steps:
1. In datasource configuration
2. Click "Test Connection" button
3. View results

### Expected Results:
- ✅ Button triggers test
- ✅ Shows sample data preview
- ✅ Displays row count
- ✅ Error details if fails
- ✅ Validation before save

---

## ✅ Test 6.7: Logic Rules - Show/Hide Questions
**Status:** ✅

### Steps:
1. Create logic rule:
   - Condition: "Are you employed?" = "Yes"
   - Action: Show question "Company name"
2. Preview form
3. Answer "Are you employed?" with "No"
4. Change to "Yes"

### Expected Results:
- ✅ "Company name" hidden by default
- ✅ Shows when condition met
- ✅ Hides when condition not met
- ✅ Smooth show/hide animation
- ✅ Works in both form modes

---

## ✅ Test 6.8: Logic Rules - Required Conditionally
**Status:** ✅

### Steps:
1. Create logic rule:
   - Condition: "Product type" = "Premium"
   - Action: Make "License key" required
2. Test with different product types

### Expected Results:
- ✅ Field optional by default
- ✅ Becomes required when condition met
- ✅ Required indicator (*) appears/disappears
- ✅ Validation enforces requirement
- ✅ Error message if missing

---

## ✅ Test 6.9: Logic Rules - Jump to Question
**Status:** ✅

### Steps:
1. Form with multiple sections/questions
2. Create logic rule:
   - Condition: "Skip survey?" = "Yes"
   - Action: Jump to Question (target question)
3. Test both paths

### Expected Results:
- ✅ Selecting "No" proceeds normally
- ✅ Selecting "Yes" jumps to target question
- ✅ Question scrolled into view and focused
- ✅ Works in conversational and traditional modes
- ✅ Progress bar accurate

---

## ✅ Test 6.10: Logic Rules - Autofill
**Status:** ✅

### Steps:
1. Create logic rule:
   - Condition: "Use billing address?" = "Yes"
   - Action: Autofill "Shipping address" with value from "Billing address"
2. Test form

### Expected Results:
- ✅ Shipping field empty initially
- ✅ Checking "Yes" copies billing address
- ✅ Shipping field becomes editable
- ✅ Can modify after autofill
- ✅ Unchecking clears autofill

---

## ✅ Test 6.11: Logic Rules - Multiple Conditions (AND)
**Status:** ✅

### Steps:
1. Create logic rule with multiple conditions:
   - Condition 1: "Age" > 18
   - Condition 2: "Country" = "USA"
   - Combinator: AND
   - Action: Show "Voting registration"
2. Test combinations

### Expected Results:
- ✅ Action only when BOTH true
- ✅ Not triggered if only one true
- ✅ Complex conditions evaluated correctly
- ✅ Clear logic indicator in UI

---

## ✅ Test 6.12: Logic Rules - Multiple Conditions (OR)
**Status:** ✅

### Steps:
1. Create logic rule:
   - Condition 1: "Student?" = "Yes"
   - Condition 2: "Senior?" = "Yes"
   - Combinator: OR
   - Action: Show "Discount code"
2. Test

### Expected Results:
- ✅ Action triggered if ANY condition true
- ✅ Works when only one matches
- ✅ Works when both match
- ✅ OR logic clearly labeled

---

## ✅ Test 6.13: Logic Builder UI - Visual Editor
**Status:** ✅

### Steps:
1. Click "Logic" button in form builder
2. Click "Add Rule"
3. Use visual builder to create rule
4. Add conditions and actions via UI

### Expected Results:
- ✅ Logic builder modal opens
- ✅ Can add conditions via dropdowns
- ✅ Can select questions, operators, values
- ✅ Can add multiple actions
- ✅ Visual preview of rule flow
- ✅ Can edit/delete rules

---

## ✅ Test 6.14: Logic Rules - Priority/Order
**Status:** ✅

### Steps:
1. Create 3 logic rules
2. Set different priorities
3. Create overlapping conditions
4. Test execution order

### Expected Results:
- ✅ Rules execute in priority order
- ✅ Can reorder rules
- ✅ Lower number = higher priority
- ✅ Later rules can override earlier ones

---

## ✅ Test 6.15: Client-Side Logic Evaluation
**Status:** ✅

### Steps:
1. Create show/hide logic rule
2. Fill form without submitting
3. Observe DevTools Network tab

### Expected Results:
- ✅ Logic evaluated in browser
- ✅ No API calls for simple logic
- ✅ Instant show/hide
- ✅ Smooth user experience

---

## ✅ Test 6.16: Server-Side Logic Validation
**Status:** ✅

### Steps:
1. Create required field logic
2. Use DevTools to bypass client logic
3. Submit form violating logic rules

### Expected Results:
- ✅ Server re-validates logic
- ✅ Submission rejected if violates rules
- ✅ Error explains logic requirement
- ✅ Prevents tampering

---




# Phase 7: Response Management

## ✅ Test 7.1: Response List - View All Responses
**Status:** ✅

### Steps:
1. Submit 10 test responses to a form
2. Login as form owner
3. Navigate to `/forms/{id}/responses/`

### Expected Results:
- ✅ All responses listed in table
- ✅ Shows submission date/time
- ✅ Shows respondent (if authenticated)
- ✅ Shows status (draft/submitted)
- ✅ Pagination if > 20 responses

---

## ✅ Test 7.2: Response List - Filtering
**Status:** ✅

### Steps:
1. Click filter options
2. Filter by:
   - Date range
   - Status
   - Respondent
3. Apply filters

### Expected Results:
- ✅ Filters applied immediately
- ✅ Results update in real-time
- ✅ Multiple filters combine (AND logic)
- ✅ "Clear filters" resets view

---

## ✅ Test 7.3: Response List - Search
**Status:** ✅

### Steps:
1. Use search box
2. Enter respondent name or answer content
3. View filtered results

### Expected Results:
- ✅ Searches across all answer text
- ✅ Partial matching works
- ✅ Case-insensitive search
- ✅ Highlights matching text (optional)

---

## ✅ Test 7.4: Response List - Sorting
**Status:** ✅

### Steps:
1. Click column headers to sort:
   - Date submitted
   - Respondent name
   - Status
2. Toggle ascending/descending

### Expected Results:
- ✅ Sorts by clicked column
- ✅ Sort indicator (▲/▼) shows
- ✅ Toggles direction on re-click
- ✅ Persists across page refreshes

---

## ✅ Test 7.5: Response List - Pagination
**Status:** ✅

### Steps:
1. Create form with 50+ responses
2. View response list
3. Navigate pages

### Expected Results:
- ✅ Shows 20 per page (configurable)
- ✅ Page numbers displayed
- ✅ Previous/Next buttons work
- ✅ Can jump to specific page
- ✅ Shows total count: "1-20 of 52"

---

## ✅ Test 7.6: Response Detail - View Single Response
**Status:** ✅

### Steps:
1. Click any response in list
2. View detail page
3. Scroll through all answers

### Expected Results:
- ✅ All questions and answers displayed
- ✅ Formatted nicely (Q&A pairs)
- ✅ File uploads show thumbnails/links
- ✅ Shows metadata section
- ✅ Timestamps for each answer (optional)

---

## ✅ Test 7.7: Response Detail - Edit Response (Admin)
**Status:** ✅

### Steps:
1. Login as admin
2. View response detail
3. Click "Edit" button
4. Modify an answer
5. Save changes

### Expected Results:
- ✅ Edit button visible to admin
- ✅ Answers become editable
- ✅ Validation still applies
- ✅ Changes saved successfully
- ✅ Edit history logged (optional)

---

## ✅ Test 7.8: Response Detail - Delete Response
**Status:** ✅

### Steps:
1. View response detail
2. Click "Delete" button
3. Confirm deletion

### Expected Results:
- ✅ Confirmation dialog appears
- ✅ Warns about permanent deletion
- ✅ Response removed from list
- ✅ Associated files also deleted
- ✅ Cannot be undone

---

## ✅ Test 7.9: Response Detail - Print View
**Status:** ✅

### Steps:
1. View response detail
2. Click "Print" button
3. Print preview opens
4. Print or save as PDF

### Expected Results:
- ✅ Print-friendly layout
- ✅ No navigation/buttons in print
- ✅ All Q&A visible
- ✅ Page breaks appropriate
- ✅ Headers/footers clean

---

## ✅ Test 7.10: Export - CSV Format
**Status:** ✅

### Steps:
1. Navigate to responses list
2. Click "Export" → "CSV"
3. Download file
4. Open in Excel/Google Sheets

### Expected Results:
- ✅ CSV file downloads
- ✅ First row is headers (question labels)
- ✅ Each row is a response
- ✅ All fields included
- ✅ Proper encoding (UTF-8)
- ✅ Commas/quotes escaped correctly

---

## ✅ Test 7.11: Export - Excel (XLSX) Format
**Status:** ✅

### Steps:
1. Click "Export" → "Excel"
2. Download file
3. Open in Microsoft Excel

### Expected Results:
- ✅ XLSX file downloads
- ✅ Formatted as table
- ✅ Headers styled (bold)
- ✅ Data types preserved (dates, numbers)
- ✅ Multiple columns for matrix questions
- ✅ File uploads show URLs

---

## ✅ Test 7.12: Export - JSON Format
**Status:** ✅

### Steps:
1. Click "Export" → "JSON"
2. Download file
3. Open in text editor or JSON viewer

### Expected Results:
- ✅ Valid JSON structure
- ✅ Array of response objects
- ✅ Nested answers array
- ✅ Includes all metadata
- ✅ Pretty-printed (readable)

---

## ✅ Test 7.13: Export - Filtered Data
**Status:** ✅

### Steps:
1. Apply filters (date range, status)
2. Export filtered results
3. Verify exported data

### Expected Results:
- ✅ Only filtered responses exported
- ✅ Export reflects current view
- ✅ Filter criteria noted in file (optional)
- ✅ Same format options available

---

# Phase 7b: Analytics

## ⬜ Test 7b.1: Analytics - Completion Rate
**Status:** ⬜

### Steps:
1. Navigate to form analytics
2. View overview statistics

### Expected Results:
- ⬜ Shows total responses started
- ⬜ Shows total responses submitted
- ⬜ Calculates completion rate (%)
- ⬜ Visual chart (pie or bar)
- ⬜ Hover shows exact numbers

---

## ⬜ Test 7b.2: Analytics - Drop-off Analysis
**Status:** ⬜

### Steps:
1. In analytics, view "Drop-off" tab
2. Review question-by-question data

### Expected Results:
- ⬜ Lists all questions
- ⬜ Shows % who reached each question
- ⬜ Shows % who answered each question
- ⬜ Identifies problematic questions
- ⬜ Visual funnel chart

---

## ⬜ Test 7b.3: Analytics - Response Time
**Status:** ⬜

### Steps:
1. View analytics dashboard
2. Check time metrics

### Expected Results:
- ⬜ Average completion time
- ⬜ Median completion time
- ⬜ Min/max times
- ⬜ Distribution graph
- ⬜ Outliers highlighted

---

## ⬜ Test 7b.4: Analytics - Question Charts (Choice Questions)
**Status:** ⬜

### Steps:
1. Create form with multiple-choice questions
2. Submit diverse responses
3. View per-question analytics

### Expected Results:
- ⬜ Bar chart for radio/checkbox
- ⬜ Pie chart option available
- ⬜ Shows vote counts and percentages
- ⬜ Interactive (hover for details)
- ⬜ Can filter by date range

---

## ⬜ Test 7b.5: Analytics - Text Response Summary
**Status:** ⬜

### Steps:
1. View analytics for text questions
2. Review summary

### Expected Results:
- ⬜ Lists all text responses
- ⬜ Shows word cloud (optional)
- ⬜ Common phrases highlighted (optional)
- ⬜ Exportable text file
- ⬜ Searchable

---

## ⬜ Test 7b.6: Analytics - Export Charts
**Status:** ⬜

### Steps:
1. View any chart in analytics
2. Right-click or use export button
3. Save as image

### Expected Results:
- ⬜ Can export as PNG
- ⬜ High resolution
- ⬜ Includes legend and labels
- ⬜ Suitable for reports

---

# Phase 8: Polish & Deployment

## ✅ Test 8.1: Email Notifications - Submission Alert
**Status:** ✅ **PASSED**

### Steps:
1. Configure form to send email on submission
2. Set recipient to form owner
3. Submit a test response
4. Check email inbox

### Expected Results:
- ✅ Email received within 1-2 minutes
- ✅ Subject clear: "New submission: [Form Title]"
- ✅ Contains response summary
- ✅ Link to view full response
- ✅ Professional formatting

---

## ✅ Test 8.2: Email Notifications - Respondent Confirmation
**Status:** ✅ **PASSED**

### Steps:
1. Enable "Send confirmation email"
2. Submit form with email question
3. Check respondent's email

### Expected Results:
- ✅ Email sent to respondent
- ✅ Thanks for submission
- ✅ Copy of answers included
- ✅ Reference number provided
- ✅ Contact info if questions

---

## ✅ Test 8.3: Email Notifications - Custom Templates
**Status:** ✅ **PASSED**

### Steps:
1. If available, customize email template
2. Add branding, custom message
3. Send test email

### Expected Results:
- ✅ Can customize subject line
- ✅ Can customize body text
- ✅ Support for variables (name, date, etc.)
- ✅ HTML formatting works
- ✅ Fallback to plain text

---

## ✅ Test 8.4: Webhooks - Configure Webhook
**Status:** ✅ **PASSED**

### Steps:
1. Navigate to form settings → Webhooks
2. Click "Add Webhook"
3. Configure:
   - URL: `https://webhook.site/{your-id}`
   - Events: Form submission
   - Secret: (optional) `test-secret-123`
4. Save

### Expected Results:
- ✅ Webhook configuration saved
- ✅ Can add multiple webhooks per form
- ✅ Can select trigger events
- ✅ Secret field for HMAC validation

---

## ✅ Test 8.5: Webhooks - Trigger on Submission
**Status:** ✅ **PASSED**

### Steps:
1. Submit a form response
2. Check webhook.site for incoming request
3. Review payload

### Expected Results:
- ✅ Webhook fired within seconds
- ✅ POST request sent
- ✅ Payload contains:
  - Event type
  - Form data
  - Response data
  - Timestamp
- ✅ Includes HMAC signature header (if secret set)

---

## ✅ Test 8.6: Webhooks - Retry Logic
**Status:** ✅ **PASSED**

### Steps:
1. Configure webhook to non-existent URL
2. Submit form
3. Check webhook delivery logs

### Expected Results:
- ✅ Initial attempt fails
- ✅ Automatic retries (5 times)
- ✅ Exponential backoff (1min, 2min, 4min, etc.)
- ✅ Logs show all attempts
- ✅ Status: "Failed" after max retries

---

## ✅ Test 8.7: Webhooks - Delivery Logs
**Status:** ✅ **PASSED**

### Steps:
1. View webhook settings
2. Click "View Delivery Log"
3. Review past deliveries

### Expected Results:
- ✅ Lists all webhook calls
- ✅ Shows status (success/failed)
- ✅ Shows HTTP status code
- ✅ Shows response body (truncated)
- ✅ Shows retry count
- ✅ Can manually retry failed

---

## ✅ Test 8.8: Approval Workflows - Create Workflow - YOU ARE HERE
**Status:** ⬜

### Steps:
1. Navigate to form settings → Approvals
2. Click "Add Approval Workflow"
3. Configure:
   - Name: "Purchase Approval"
   - Require all steps: Yes
4. Add steps:
   - Step 1: Manager approval
   - Step 2: Finance approval
5. Save

### Expected Results:
- ✅ Workflow created
- ✅ Steps listed in order
- ✅ Can configure approvers per step
- ✅ Can set step timeouts

---

## ✅ Test 8.9: Approval Workflows - Submit for Approval
**Status:** ⬜

### Steps:
1. Submit form that has approval workflow
2. Check submission status
3. Login as first approver

### Expected Results:
- ✅ Response status: "Pending Approval"
- ✅ Email sent to first approver
- ✅ Approver sees pending request
- ✅ Can view full response

---

## ✅ Test 8.10: Approval Workflows - Approve Step
**Status:** ⬜

### Steps:
1. As approver, view pending request
2. Add comment (optional)
3. Click "Approve"
4. Check next step

### Expected Results:
- ✅ Step marked as approved
- ✅ Comment saved
- ✅ Advances to next step
- ✅ Email sent to next approver
- ✅ Submitter notified of progress

---

## ✅ Test 8.11: Approval Workflows - Reject Submission
**Status:** ⬜

### Steps:
1. As approver, click "Reject"
2. Enter rejection reason
3. Submit rejection

### Expected Results:
- ✅ Workflow canceled or returns to previous step
- ✅ Submitter notified via email
- ✅ Rejection reason visible
- ✅ Can resubmit if configured

---

## ✅ Test 8.12: Approval Workflows - Final Approval
**Status:** ⬜

### Steps:
1. Approve all steps in workflow
2. Check response status
3. Verify notifications

### Expected Results:
- ✅ Response status: "Approved"
- ✅ Submitter notified of approval
- ✅ Form owner notified
- ✅ Workflow complete timestamp recorded

---

## ✅ Test 8.13: QR Code Generation
**Status:** ⬜

### Steps:
1. Open published form
2. Click "Share" → "QR Code"
3. Download or display QR code
4. Scan with phone

### Expected Results:
- ✅ QR code generated instantly
- ✅ Can download as PNG
- ✅ Scanning opens form URL
- ✅ Works on mobile devices
- ✅ High quality image

---

## ✅ Test 8.14: Embed Options - iframe
**Status:** ⬜

### Steps:
1. Click "Share" → "Embed"
2. Select "iframe" option
3. Copy embed code
4. Paste in test HTML page
5. Open page in browser

### Expected Results:
- ✅ Embed code provided
- ✅ iframe loads form correctly
- ✅ Responsive sizing options
- ✅ Form fully functional in iframe
- ✅ Can customize width/height

---

## ✅ Test 8.15: Embed Options - Modal Popup
**Status:** ⬜

### Steps:
1. Select "Modal" embed option
2. Copy JavaScript snippet
3. Add to webpage
4. Test trigger button

### Expected Results:
- ✅ Button/link triggers modal
- ✅ Modal overlay displays
- ✅ Form loads in modal
- ✅ Close button works
- ✅ Can submit from modal

---

## ✅ Test 8.16: Embed Options - Drawer/Slide-in
**Status:** ⬜

### Steps:
1. Select "Drawer" embed option
2. Configure position (right/left)
3. Test on webpage

### Expected Results:
- ✅ Drawer slides in from side
- ✅ Position configurable
- ✅ Smooth animation
- ✅ Can close drawer
- ✅ Form functional in drawer

---

## ✅ Test 8.17: Form Duplication with All Features
**Status:** ⬜

### Steps:
1. Create complex form with:
   - Multiple sections
   - Various question types
   - Logic rules
   - Dynamic dropdowns
   - Theme customization
2. Duplicate form
3. Verify all copied

### Expected Results:
- ✅ All sections copied
- ✅ All questions copied
- ✅ Logic rules copied
- ✅ Datasource links preserved
- ✅ Theme settings copied
- ✅ Webhooks NOT copied (by design)

---

## ✅ Test 8.18: Form Templates
**Status:** ⬜

### Steps:
1. If templates feature exists:
2. Browse available templates
3. Create form from template
4. Customize template

### Expected Results:
- ✅ Template gallery available
- ✅ Preview templates before use
- ✅ Creates form with template structure
- ✅ Fully customizable after creation
- ✅ Can save own templates

---

## ✅ Test 8.19: Health Check Endpoint
**Status:** ⬜

### Steps:
1. Navigate to `/health/`
2. View response

### Expected Results:
- ✅ Returns 200 OK
- ✅ JSON response with status
- ✅ Shows DB connection status
- ✅ Shows system info (optional)
- ✅ No authentication required

---

## ✅ Test 8.20: Multi-Language Support (if implemented)
**Status:** ⬜

### Steps:
1. Change language in settings
2. Navigate form builder
3. View public form

### Expected Results:
- ✅ UI translates to selected language
- ✅ Form content stays in original language
- ✅ Can translate form content per language
- ✅ Language switcher visible

---

# Cross-Phase Integration Tests

## ✅ Test I.1: Complete Form Lifecycle
**Status:** ⬜

### Steps:
1. Create new form as `designer1`
2. Add 3 sections with 10 questions
3. Configure theme
4. Add logic rules (2-3 rules)
5. Publish form
6. Share with `viewer1`
7. Submit 5 responses
8. View analytics
9. Export responses
10. Archive form

### Expected Results:
- ✅ All steps complete without errors
- ✅ Data persists correctly
- ✅ Sharing works
- ✅ Analytics accurate
- ✅ Export contains all data

---

## ✅ Test I.2: Complex Logic Scenario
**Status:** ⬜

### Steps:
1. Create form with:
   - Q1: "Are you a student?" (Yes/No)
   - Q2: "School name" (hidden, shows if Q1=Yes)
   - Q3: "Are you employed?" (Yes/No)
   - Q4: "Company name" (hidden, shows if Q3=Yes)
   - Q5: "Annual income" (required if Q3=Yes)
2. Test all combinations

### Expected Results:
- ✅ Q2 shows only when Q1=Yes
- ✅ Q4 shows only when Q3=Yes
- ✅ Q5 required only when Q3=Yes
- ✅ Can navigate back and forth
- ✅ Logic persists on browser refresh

---

## ✅ Test I.3: File Upload + Logic + Approval
**Status:** ⬜

### Steps:
1. Create form with:
   - File upload question
   - Logic rule based on uploaded file type
   - Approval workflow
2. Submit with file attachment
3. Process through approval

### Expected Results:
- ✅ File uploads successfully
- ✅ Logic evaluates correctly
- ✅ File visible to approvers
- ✅ Approval completes
- ✅ File preserved in final response

---

## ✅ Test I.4: Dynamic Dropdown + Cascading + Logic
**Status:** ⬜

### Steps:
1. Country dropdown (dynamic from DB)
2. State dropdown (cascading from Country)
3. Logic: If Country = "USA", show "SSN" field
4. Test form

### Expected Results:
- ✅ Country populates from DB
- ✅ State filters by Country
- ✅ SSN shows only for USA
- ✅ All interactions smooth
- ✅ Data saves correctly

---

## ✅ Test I.5: Webhook + Email + Approval Chain
**Status:** ⬜

### Steps:
1. Configure:
   - Webhook on submission
   - Email to owner on submission
   - 2-step approval workflow
   - Email on approval completion
2. Submit form
3. Track all notifications

### Expected Results:
- ✅ Webhook fires immediately
- ✅ Owner receives email
- ✅ First approver notified
- ✅ Each approval sends email
- ✅ Final approval triggers completion email
- ✅ All events logged

---

## ✅ Test I.6: Long Form Performance
**Status:** ⬜

### Steps:
1. Create form with:
   - 50 questions
   - 10 sections
   - 5 logic rules
   - 3 dynamic dropdowns
2. Fill and submit
3. Monitor performance

### Expected Results:
- ✅ Form loads in < 3 seconds
- ✅ Smooth scrolling/navigation
- ✅ Logic evaluates quickly
- ✅ Auto-save doesn't lag
- ✅ Submit processes in < 2 seconds

---

## ✅ Test I.7: Mobile Responsiveness - Full Journey
**Status:** ⬜

### Steps:
1. Open form builder on mobile/tablet
2. Create simple form
3. Preview on mobile
4. Submit from mobile device
5. View responses on mobile

### Expected Results:
- ✅ Builder usable on tablet (simplified)
- ✅ Form perfectly responsive
- ✅ Touch-friendly controls
- ✅ Keyboard doesn't break layout
- ✅ All features accessible

---

## ✅ Test I.8: Browser Compatibility
**Status:** ⬜

### Steps:
Test in browsers:
1. Chrome/Edge (latest)
2. Firefox (latest)
3. Safari (macOS/iOS)
4. Mobile browsers

### Expected Results:
- ✅ Works in all modern browsers
- ✅ Consistent UI across browsers
- ✅ No JavaScript errors
- ✅ localStorage works
- ✅ File uploads work

---

## ✅ Test I.9: Security - XSS Prevention
**Status:** ⬜

### Steps:
1. Try to inject scripts in:
   - Form title
   - Question labels
   - Help text
   - Response answers
2. Submit and view

### Expected Results:
- ✅ Scripts not executed
- ✅ HTML entities escaped
- ✅ Displays safely
- ✅ No console errors
- ✅ Admin panel safe

---

## ✅ Test I.10: Security - CSRF Protection
**Status:** ⬜

### Steps:
1. Use external form to POST to API
2. Try to submit without CSRF token
3. Verify rejection

### Expected Results:
- ✅ Request rejected (403)
- ✅ Error: "CSRF token missing"
- ✅ Valid token required
- ✅ Token rotates on login

---

## ✅ Test I.11: Concurrent Users - Form Editing
**Status:** ⬜

### Steps:
1. Login as `designer1` in Browser 1
2. Login as same user in Browser 2
3. Edit same form in both
4. Save changes from both

### Expected Results:
- ✅ Both can edit simultaneously
- ✅ Changes might conflict (last save wins)
- ✅ Warning about concurrent editing (optional)
- ✅ Version history preserved
- ✅ No data corruption

---

## ✅ Test I.12: Form Import/Export (if implemented)
**Status:** ⬜

### Steps:
1. Export form as JSON
2. Delete form
3. Import JSON back
4. Verify all data restored

### Expected Results:
- ✅ Export includes all form data
- ✅ Import recreates form exactly
- ✅ New IDs generated
- ✅ No data loss
- ✅ Can import to different account

---

# Deployment & Infrastructure Tests

## ✅ Test D.1: Docker Container Build
**Status:** ⬜

### Steps:
```bash
cd docker
docker-compose build
```

### Expected Results:
- ✅ Build completes without errors
- ✅ All dependencies installed
- ✅ Image size reasonable (< 2GB)
- ✅ No security vulnerabilities

---

## ✅ Test D.2: Docker Container Startup
**Status:** ⬜

### Steps:
```bash
docker-compose up -d
docker-compose logs -f
```

### Expected Results:
- ✅ Containers start successfully
- ✅ Django server running
- ✅ MySQL connected
- ✅ No errors in logs
- ✅ Health check passes

---

## ✅ Test D.3: Environment Variables
**Status:** ⬜

### Steps:
1. Configure `.env` file
2. Set various options:
   - DEBUG=False
   - SECRET_KEY=new-key
   - EMAIL_HOST=smtp.gmail.com
3. Restart server

### Expected Results:
- ✅ All env vars loaded
- ✅ Settings applied correctly
- ✅ Sensitive data not exposed
- ✅ Defaults work if not set

---

## ✅ Test D.4: Static Files Collection
**Status:** ⬜

### Steps:
```bash
python manage.py collectstatic
```

### Expected Results:
- ✅ Collects all static files
- ✅ No missing files
- ✅ Files served correctly in production
- ✅ CSS/JS minified (if configured)

---

## ✅ Test D.5: Database Migrations in Production
**Status:** ⬜

### Steps:
```bash
python manage.py migrate
```

### Expected Results:
- ✅ All migrations apply
- ✅ No errors
- ✅ Database schema correct
- ✅ Can roll back if needed

---

## ✅ Test D.6: Backup & Restore
**Status:** ⬜

### Steps:
1. Create database backup
2. Make changes to forms
3. Restore backup
4. Verify data

### Expected Results:
- ✅ Backup script works
- ✅ Includes all tables
- ✅ Restore successful
- ✅ Data integrity maintained
- ✅ File uploads also backed up

---

# Test Summary Report Template

After completing tests, fill out this summary:

## Overall Results

| Phase | Total Tests | Passed | Failed | Skipped | Pass Rate |
|-------|-------------|--------|--------|---------|-----------|
| **Phase 1** ✅ | 8 | **8** | **0** | **0** | **100%** |
| **Phase 2** ✅ | 18 | **18** | **0** | **0** | **100%** |
| **Phase 3** ✅ | 12 | **12** | **0** | **0** | **100%** |
| **Phase 4** ✅ | 20 | **20** | **0** | **0** | **100%** |
| **Phase 5** ✅ | 25 | **25** | **0** | **0** | **100%** |
| **Phase 6** ✅ | 16 | **16** | **0** | **0** | **100%** |
| Phase 7 | 19 | ___ | ___ | ___ | ___% |
| Phase 8 | 20 | ___ | ___ | ___ | ___% |
| Integration | 12 | ___ | ___ | ___ | ___% |
| Deployment | 6 | ___ | ___ | ___ | ___% |
| **TOTAL** | **156** | **99** | **0** | **57** | **63.5%** |

## Critical Issues Found

| Test ID | Description | Severity | Status |
|---------|-------------|----------|--------|
| ___ | ___ | High/Medium/Low | Open/Fixed |

## Notes

- Testing completed by: ___________
- Date completed: ___________
- Environment: Development / Staging / Production
- Additional comments: ___________

---

---

## 18. Conditional Blocks in Notifications

**Feature:** Dynamic email content using conditional blocks (Gravity Forms-style)  
**Status:** ✅ Implemented (2026-01-11)  
**Documentation:** `docs/CONDITIONAL_BLOCKS_FEATURE.md`

### 18.1 Basic Conditional Block Tests

#### Test 18.1.1: Simple "is" Operator
**Steps:**
1. Create notification with: `[if field:5 is "VIP"]Welcome VIP![/if]`
2. Submit form with field 5 = "VIP"
3. Check email received

**Expected:**
- Email contains "Welcome VIP!"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.1.2: "is" Operator - False Condition
**Steps:**
1. Create notification with: `[if field:5 is "VIP"]Welcome VIP![/if]`
2. Submit form with field 5 = "Regular"
3. Check email received

**Expected:**
- Email does NOT contain "Welcome VIP!"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.1.3: Case-Insensitive Comparison
**Steps:**
1. Create notification with: `[if field:5 is "admin"]Admin user[/if]`
2. Submit form with field 5 = "ADMIN"
3. Check email received

**Expected:**
- Email contains "Admin user" (case-insensitive match)

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.2 Else Block Tests

#### Test 18.2.1: Else Block - True Condition
**Steps:**
1. Create notification with: `[if field:5 is "VIP"]VIP content[else]Regular content[/if]`
2. Submit form with field 5 = "VIP"
3. Check email

**Expected:**
- Email contains "VIP content"
- Email does NOT contain "Regular content"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.2.2: Else Block - False Condition
**Steps:**
1. Create notification with: `[if field:5 is "VIP"]VIP content[else]Regular content[/if]`
2. Submit form with field 5 = "Regular"
3. Check email

**Expected:**
- Email contains "Regular content"
- Email does NOT contain "VIP content"

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.3 Operator Tests

#### Test 18.3.1: "contains" Operator
**Steps:**
1. Create notification with: `[if field:10 contains "urgent"]Priority handling[/if]`
2. Submit form with field 10 = "This is urgent"
3. Check email

**Expected:**
- Email contains "Priority handling"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.3.2: "greater_than" Operator
**Steps:**
1. Create notification with: `[if field:15 greater_than "100"]High value[/if]`
2. Submit form with field 15 = "150"
3. Check email

**Expected:**
- Email contains "High value"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.3.3: "is_empty" Operator
**Steps:**
1. Create notification with: `[if field:20 is_empty]No comment provided[/if]`
2. Submit form leaving field 20 empty
3. Check email

**Expected:**
- Email contains "No comment provided"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.3.4: "is_not_empty" Operator
**Steps:**
1. Create notification with: `[if field:20 is_not_empty]Comment: {field:20}[/if]`
2. Submit form with field 20 = "Some comment"
3. Check email

**Expected:**
- Email contains "Comment: Some comment"

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.4 Advanced Tests

#### Test 18.4.1: Nested Conditions
**Steps:**
1. Create notification with:
   ```
   [if field:5 is "VIP"]
   VIP Member
   [if field:10 greater_than "1000"]
   Platinum VIP
   [/if]
   [/if]
   ```
2. Submit form with field 5 = "VIP" and field 10 = "5000"
3. Check email

**Expected:**
- Email contains "VIP Member"
- Email contains "Platinum VIP"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.4.2: Multiple Independent Blocks
**Steps:**
1. Create notification with:
   ```
   [if field:5 is "admin"]Admin user[/if]
   [if field:10 is "urgent"]Urgent request[/if]
   ```
2. Submit form with field 5 = "admin" and field 10 = "urgent"
3. Check email

**Expected:**
- Email contains both "Admin user" and "Urgent request"

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.4.3: HTML Content Preservation
**Steps:**
1. Create notification with:
   ```
   [if field:5 is "urgent"]
   <div style="background-color: red; padding: 10px;">
   <strong>URGENT!</strong>
   </div>
   [/if]
   ```
2. Submit form with field 5 = "urgent"
3. Check email HTML

**Expected:**
- HTML styling preserved in email
- Red background and bold text display correctly

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.4.4: Combining with Merge Tags
**Steps:**
1. Create notification with:
   ```
   [if field:5 is "VIP"]
   Dear {field:1}, as a VIP member since {submission_date}, you receive special treatment.
   [/if]
   ```
2. Submit form with field 5 = "VIP" and field 1 = "John"
3. Check email

**Expected:**
- Merge tags processed correctly within conditional block
- Email shows actual name and date

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.5 UI Builder Tests

#### Test 18.5.1: Insert Conditional Block via UI
**Steps:**
1. Open notification editor
2. Click "Conditional Block" button
3. Select field from dropdown
4. Select operator "is"
5. Enter value "VIP"
6. Click "Insert Block"

**Expected:**
- Block syntax inserted into message textarea
- Syntax is correct: `[if field:ID is "VIP"]...`

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.5.2: Insert Block with Else
**Steps:**
1. Open notification editor
2. Click "Conditional Block" button
3. Select field
4. Select operator
5. Enter value
6. Check "Include [else] block"
7. Click "Insert Block"

**Expected:**
- Block with [else] inserted
- Format: `[if ...]...[else]...[/if]`

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.5.3: Operator Without Value (is_empty)
**Steps:**
1. Open conditional block builder
2. Select field
3. Select operator "is_empty"
4. Verify value field is hidden
5. Click "Insert Block"

**Expected:**
- Value field hidden for is_empty operator
- Correct syntax inserted: `[if field:ID is_empty]`

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.6 Edge Cases & Error Handling

#### Test 18.6.1: Invalid Syntax - Missing Closing Tag
**Steps:**
1. Create notification with: `[if field:5 is "VIP"]Content`
2. Submit form
3. Check email

**Expected:**
- Email sent successfully (graceful degradation)
- Invalid block ignored or shown as-is

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.6.2: Non-Existent Field
**Steps:**
1. Create notification with: `[if field:999 is "value"]Content[/if]`
2. Submit form (field 999 doesn't exist)
3. Check email

**Expected:**
- Email sent successfully
- Block evaluates to false (no content shown)

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.6.3: Numeric Comparison with Non-Numeric Value
**Steps:**
1. Create notification with: `[if field:5 greater_than "100"]Content[/if]`
2. Submit form with field 5 = "not a number"
3. Check email

**Expected:**
- Email sent successfully
- Block evaluates to false (no content shown)

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.6.4: Empty Value Comparison
**Steps:**
1. Create notification with: `[if field:5 is ""]Empty[else]Not empty[/if]`
2. Submit form leaving field 5 empty
3. Check email

**Expected:**
- Email contains "Empty"

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.7 Real-World Scenarios

#### Test 18.7.1: Customer Type Personalization
**Steps:**
1. Create form with "Customer Type" dropdown (field 5)
2. Create notification:
   ```
   [if field:5 is "VIP"]
   <h2>Welcome Back, VIP Member!</h2>
   <p>Enjoy your exclusive benefits.</p>
   [else]
   <h2>Welcome!</h2>
   <p>Thank you for your submission.</p>
   [/if]
   ```
3. Submit as VIP
4. Submit as Regular
5. Check both emails

**Expected:**
- VIP submission shows VIP greeting
- Regular submission shows standard greeting

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.7.2: Priority-Based Alert
**Steps:**
1. Create form with "Priority" field (field 10)
2. Create notification:
   ```
   <h3>New Support Request</h3>
   [if field:10 is "Urgent"]
   <div style="background: #fee; border-left: 4px solid #c00; padding: 12px;">
   ⚠️ URGENT REQUEST - IMMEDIATE ATTENTION REQUIRED
   </div>
   [/if]
   <p>Priority: {field:10}</p>
   ```
3. Submit urgent request
4. Check email

**Expected:**
- Urgent alert box appears in email
- Styled with red background

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.7.3: Conditional Instructions
**Steps:**
1. Create form with "Product Type" field (field 8)
2. Create notification:
   ```
   [if field:8 is "Digital Download"]
   Your download link will be sent within 5 minutes.
   [/if]
   [if field:8 is "Physical Product"]
   Your order will ship in 2-3 business days.
   [/if]
   ```
3. Submit with "Digital Download"
4. Submit with "Physical Product"
5. Check both emails

**Expected:**
- Digital order shows download instructions
- Physical order shows shipping instructions

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.8 Performance Tests

#### Test 18.8.1: Multiple Nested Blocks Performance
**Steps:**
1. Create notification with 10 nested conditional blocks
2. Submit form
3. Check notification log processing time

**Expected:**
- Email sent successfully
- Processing time < 100ms

**Actual:**
- [ ] Pass
- [ ] Fail
- Processing time: _____ ms

---

#### Test 18.8.2: Large Email with Many Blocks
**Steps:**
1. Create notification with 20+ conditional blocks
2. Submit form
3. Check email delivery

**Expected:**
- All blocks processed correctly
- Email sent successfully
- No timeout errors

**Actual:**
- [ ] Pass
- [ ] Fail

---

### 18.9 Documentation Tests

#### Test 18.9.1: Documentation Accuracy
**Steps:**
1. Review `CONDITIONAL_BLOCKS_FEATURE.md`
2. Test each example in documentation
3. Verify all operators work as documented

**Expected:**
- All examples work correctly
- Documentation matches actual behavior

**Actual:**
- [ ] Pass
- [ ] Fail

---

#### Test 18.9.2: Quick Reference Accuracy
**Steps:**
1. Review `CONDITIONAL_BLOCKS_QUICK_REFERENCE.md`
2. Test operator cheat sheet examples
3. Verify syntax patterns

**Expected:**
- All quick reference examples work
- Syntax patterns are correct

**Actual:**
- [ ] Pass
- [ ] Fail

---

**End of Test Plan**




OTHER FEATURES:

update notification to not only store/ send the values but also labels. e.g in a select drop down the value is a number but text in visual

auto populate another field based on anser of another


Additional Fields:


https://docs.gravityforms.com/chained-selects/
https://docs.gravityforms.com/consent/

