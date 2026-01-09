# Database Actions - Frontend Integration Guide
**Date:** 2026-01-07  
**Status:** 🔄 **Implementation Guide**

---

## ✅ Completed

1. ✅ Backend models (100%)
2. ✅ Transformation engine (27 types)
3. ✅ Condition engine (15 operators)
4. ✅ SQL builders (4 types)
5. ✅ Admin & Form Builder APIs
6. ✅ Database migrations
7. ✅ UI routes & views
8. ✅ **Admin UI page** (`/data-management/database-actions/`)

---

## 🔄 Remaining: Webhooks Modal Integration

### File: `backend/templates/forms/builder.html`

This large file (7,859 lines) needs modifications to add a "Database Actions" tab to the existing Webhooks modal.

### Changes Required:

#### 1. Add State Variables (around line 4813)

**Find:**
```javascript
webhooksTab: 'config',  // 'config' or 'logs'
```

**Change to:**
```javascript
webhooksTab: 'config',  // 'config', 'database_actions', or 'logs'

// Database Actions state
databaseActions: [],
assignedDatabaseActions: [],
availableDatabaseActions: [],
loadingDatabaseActions: false,
```

#### 2. Add Tab Button (around line 3788-3800)

**Find the tabs section** (around line 3788):
```html
<div class="flex border-b border-gray-200 -mb-6">
    <button @click="webhooksTab = 'config'"
            ...>
        Configuration
    </button>
</div>
```

**Add new tab button after Configuration:**
```html
<button @click="webhooksTab = 'database_actions'; loadAvailableDatabaseActions()"
        :class="webhooksTab === 'database_actions' ? 'border-primary-500 text-primary-600' : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'"
        class="py-3 px-4 text-sm font-medium border-b-2 transition-colors">
    <span class="flex items-center gap-2">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                  d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4"/>
        </svg>
        Database Actions
    </span>
</button>
```

#### 3. Add Tab Content (after webhooks config tab content)

**Add this new section after the Configuration tab content** (around line 4600):

```html
<!-- Database Actions Tab -->
<template x-if="webhooksTab === 'database_actions'">
    <div class="p-6">
        <div class="mb-6">
            <h3 class="text-base font-medium text-gray-900 mb-2">Assigned Database Actions</h3>
            <p class="text-sm text-gray-500 mb-4">
                Database actions will execute when this form is submitted, writing data to external databases.
            </p>
            
            <!-- Assign Action Button -->
            <div class="mb-4">
                <div class="flex items-center gap-3">
                    <select x-model="selectedDatabaseAction" 
                            class="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm">
                        <option value="">Select a database action...</option>
                        <template x-for="action in availableDatabaseActions" :key="action.id">
                            <option :value="action.id" 
                                    x-text="`${action.name} (${action.operation_type}) → ${action.datasource_name}`"></option>
                        </template>
                    </select>
                    <button @click="assignDatabaseAction()" 
                            :disabled="!selectedDatabaseAction"
                            class="px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed">
                        Assign Action
                    </button>
                </div>
            </div>
            
            <!-- Empty State -->
            <template x-if="assignedDatabaseActions.length === 0">
                <div class="text-center py-12 bg-gray-50 rounded-xl border-2 border-dashed border-gray-300">
                    <svg class="w-12 h-12 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                              d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7"/>
                    </svg>
                    <h4 class="text-sm font-medium text-gray-900 mb-1">No Database Actions</h4>
                    <p class="text-sm text-gray-500">Select a database action above to assign it to this form</p>
                </div>
            </template>
            
            <!-- Assigned Actions List -->
            <div class="space-y-3">
                <template x-for="(assignment, index) in assignedDatabaseActions" :key="assignment.id">
                    <div class="border border-gray-200 rounded-lg p-4 hover:border-gray-300 transition-colors bg-white">
                        <div class="flex items-start justify-between">
                            <div class="flex-1 min-w-0">
                                <div class="flex items-center gap-3 mb-2">
                                    <!-- Active Toggle -->
                                    <button @click="toggleDatabaseActionActive(assignment)"
                                            :class="assignment.is_active ? 'bg-green-500' : 'bg-gray-300'"
                                            class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors">
                                        <span :class="assignment.is_active ? 'translate-x-5' : 'translate-x-1'"
                                              class="inline-block h-3 w-3 transform rounded-full bg-white transition-transform"></span>
                                    </button>
                                    
                                    <!-- Action Info -->
                                    <div class="flex-1 min-w-0">
                                        <h4 class="text-sm font-medium text-gray-900" 
                                            x-text="assignment.database_action_name"></h4>
                                        <p class="text-xs text-gray-500 mt-0.5" 
                                           x-text="assignment.database_action_description"></p>
                                    </div>
                                </div>
                                
                                <!-- Operation Type -->
                                <div class="flex items-center gap-2 mt-2">
                                    <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium"
                                          :class="{
                                              'bg-blue-100 text-blue-800': assignment.database_action_type === 'INSERT',
                                              'bg-purple-100 text-purple-800': assignment.database_action_type === 'UPDATE',
                                              'bg-indigo-100 text-indigo-800': assignment.database_action_type === 'UPSERT',
                                              'bg-green-100 text-green-800': assignment.database_action_type === 'BULK_INSERT'
                                          }"
                                          x-text="assignment.database_action_type"></span>
                                    
                                    <span class="text-xs text-gray-500">
                                        Order: <span x-text="assignment.execution_order"></span>
                                    </span>
                                </div>
                            </div>
                            
                            <!-- Actions -->
                            <div class="flex items-center gap-2 ml-4">
                                <!-- View Logs Button -->
                                <button @click="viewDatabaseActionLogs(assignment)"
                                        class="p-2 text-gray-600 hover:bg-gray-100 rounded-lg"
                                        title="View execution logs">
                                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                              d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
                                    </svg>
                                </button>
                                
                                <!-- Remove Button -->
                                <button @click="removeDatabaseAction(assignment)"
                                        class="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                                        title="Remove assignment">
                                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" 
                                              d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
                                    </svg>
                                </button>
                            </div>
                        </div>
                    </div>
                </template>
            </div>
        </div>
    </div>
</template>
```

#### 4. Add JavaScript Functions (around line 5500+)

**Add these functions to the Alpine.js component:**

```javascript
// Database Actions Functions
selectedDatabaseAction: null,

async loadAvailableDatabaseActions() {
    this.loadingDatabaseActions = true;
    try {
        const response = await fetch(`/api/forms/${this.formId}/database-actions/available/`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('access_token')}`
            }
        });
        const data = await response.json();
        this.availableDatabaseActions = data.data || [];
        
        // Also load assigned actions
        await this.loadAssignedDatabaseActions();
    } catch (error) {
        console.error('Failed to load database actions:', error);
    } finally {
        this.loadingDatabaseActions = false;
    }
},

async loadAssignedDatabaseActions() {
    try {
        const response = await fetch(`/api/forms/${this.formId}/database-actions/`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('access_token')}`
            }
        });
        const data = await response.json();
        this.assignedDatabaseActions = data.data || [];
    } catch (error) {
        console.error('Failed to load assigned actions:', error);
    }
},

async assignDatabaseAction() {
    if (!this.selectedDatabaseAction) return;
    
    try {
        const response = await fetch(`/api/forms/${this.formId}/database-actions/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('access_token')}`
            },
            body: JSON.stringify({
                database_action: this.selectedDatabaseAction,
                is_active: true,
                execution_order: this.assignedDatabaseActions.length
            })
        });
        
        if (!response.ok) throw new Error('Failed to assign');
        
        await this.loadAssignedDatabaseActions();
        this.selectedDatabaseAction = null;
        this.showToast('Database action assigned successfully');
    } catch (error) {
        console.error('Failed to assign:', error);
        alert('Failed to assign database action');
    }
},

async toggleDatabaseActionActive(assignment) {
    try {
        const response = await fetch(`/api/forms/${this.formId}/database-actions/${assignment.id}/`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('access_token')}`
            },
            body: JSON.stringify({
                is_active: !assignment.is_active
            })
        });
        
        if (!response.ok) throw new Error('Failed to toggle');
        
        await this.loadAssignedDatabaseActions();
    } catch (error) {
        console.error('Failed to toggle:', error);
    }
},

async removeDatabaseAction(assignment) {
    if (!confirm('Remove this database action assignment?')) return;
    
    try {
        const response = await fetch(`/api/forms/${this.formId}/database-actions/${assignment.id}/`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('access_token')}`
            }
        });
        
        if (!response.ok) throw new Error('Failed to remove');
        
        await this.loadAssignedDatabaseActions();
        this.showToast('Database action removed');
    } catch (error) {
        console.error('Failed to remove:', error);
        alert('Failed to remove database action');
    }
},

async viewDatabaseActionLogs(assignment) {
    // TODO: Show logs modal (similar to webhook logs)
    alert('View logs for: ' + assignment.database_action_name);
},
```

---

## 📝 Implementation Steps

1. **Open** `backend/templates/forms/builder.html`

2. **Search** for line 4813 (`webhooksTab: 'config'`)
   - Add new state variables

3. **Search** for line 3788 (webhooks tabs section)
   - Add "Database Actions" tab button

4. **Search** for end of Configuration tab content (~line 4600)
   - Add Database Actions tab content HTML

5. **Search** for Alpine.js functions section (~line 5500)
   - Add database actions JavaScript functions

6. **Save** and test in browser

---

## 🧪 Testing

1. **Navigate** to form builder
2. **Click** "Webhooks" button in header
3. **Click** "Database Actions" tab
4. **Select** a database action from dropdown
5. **Click** "Assign Action"
6. **Verify** action appears in list
7. **Toggle** active/inactive
8. **Remove** action

---

## ⚠️ Note

The builder.html file is very large (7,859 lines). Consider breaking it into smaller components or using Alpine.js components for better maintainability in future refactoring.

---

## 🎯 Alternative: Quick Test Access

For quick testing without full UI integration, you can:

1. **Use Django Admin:**
   - Visit: `/admin/database_actions/`
   - Create and manage actions

2. **Use API directly:**
   - Postman/curl to test all endpoints
   - Assign actions via API
   - Trigger executions

3. **Admin UI:**
   - Visit: `/data-management/database-actions/`
   - Full-featured admin interface (✅ complete)

---

**The core backend is 100% functional. UI integration is optional for testing!**

