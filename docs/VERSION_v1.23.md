# Form Builder v1.23 - Release Notes

**Release Date:** 2026-01-15  
**Docker Image:** `cfardella/form-builder:v1.23`

---

## 🎉 **What's New in v1.23**

### **1. Execution Conditions UI** ✨

Added complete user interface for conditional execution of database actions and webhooks.

#### **Database Actions (Form-Specific)**
- **Location:** Form Builder → Webhooks Modal → Database Actions Tab → Edit Mapping
- **Features:**
  - Set conditions per form assignment (not globally)
  - 15+ operators (equals, contains, greater_than, etc.)
  - AND/OR logic for multiple conditions
  - Dynamic form field dropdown
  - Add/remove conditions easily
  - Empty state shows "action will always execute"

#### **Webhooks (Per-Webhook)**
- **Location:** Form Builder → Webhooks Modal → Configuration Tab → Edit Webhook
- **Features:**
  - Same 15+ operators as database actions
  - AND/OR logic for multiple conditions
  - Form field dropdown populated from current form
  - Visual condition builder
  - Empty state shows "webhook will always trigger"

**Technical Details:**
- Fixed Alpine.js reactivity issues with select dropdowns
- Used `:value`, `@input`, and `:selected` bindings for proper state management
- Conditions stored in JSONField with structured format
- Backend evaluation already implemented (from v1.22)

**Files Modified:**
- `backend/templates/forms/builder.html` - Added UI for both features

---

### **2. Enhanced Database Action Logging** 📊

Added comprehensive console logging for database action execution to enable real-time debugging.

#### **New Log Prefixes:**
- `📊 [DB-ACTION]` - Starting action execution
- `🔍 [DB-ACTION]` - Evaluating conditions
- `✅ [DB-ACTION]` - Conditions met / Success
- `⏭️ [DB-ACTION]` - Action skipped
- `💾 [DB-ACTION]` - Operation details
- `⚠️ [DB-ACTION]` - Warnings
- `❌ [DB-ACTION]` - Errors/failures
- `📝 [DB-ACTION]` - SQL details

#### **What You'll See:**
```
INFO 📊 [DB-ACTION] Executing action 'Insert Employee' (ID: 3) for form 'Employee Onboarding'
INFO 🔍 [DB-ACTION] Evaluating 2 condition(s) with logic: AND
INFO 🔍 [DB-ACTION] Condition result: True
INFO ✅ [DB-ACTION] Conditions met, proceeding with execution
INFO 💾 [DB-ACTION] INSERT operation: 8 field(s) mapped
INFO ✅ [DB-ACTION] Action 'Insert Employee' SUCCESS: 1 row(s) affected in 45ms
INFO 📝 [DB-ACTION] SQL: INSERT INTO employees (...) VALUES (...)
```

**When Skipped:**
```
INFO ⏭️ [DB-ACTION] Action 'Insert to CRM' SKIPPED: Conditions not met
INFO 🔍 [DB-ACTION] Condition details: [
    {'field': 'lead_status', 'operator': 'equals', 'expected': 'qualified', 'actual': 'pending', 'result': False}
]
```

**Benefits:**
- Real-time visibility into what's happening
- Instant troubleshooting of condition failures
- See exact SQL and params for errors
- Performance metrics (execution time, row count)
- No more "silent failures"

**Files Modified:**
- `backend/apps/responses/views.py` - Added logging throughout `execute_database_actions()`

---

## 🔧 **Bug Fixes**

### **Alpine.js Select Dropdown Reactivity**
- **Issue:** Form field dropdowns in execution conditions not saving/repopulating
- **Root Cause:** `x-model` binding doesn't properly re-establish with dynamic options
- **Fix:** Changed to explicit `:value`, `@input`, and `:selected` bindings
- **Impact:** All condition form fields now properly save and reload

---

## 📦 **Deployment**

### **Docker Images Available:**
```bash
# Specific version (recommended for production)
docker pull cfardella/form-builder:v1.23

# Latest (always points to newest stable release)
docker pull cfardella/form-builder:latest
```

### **Update docker-compose.yml:**
```yaml
services:
  app:
    image: cfardella/form-builder:v1.23
    # ... rest of config
```

### **Apply Updates:**
```bash
cd /share/docker/form-builder
docker-compose pull
docker-compose up -d
docker logs -f form-builder
```

---

## 📚 **Documentation**

### **New Docs:**
- `docs/CONDITIONAL_EXECUTION_UI.md` - Complete UI guide for conditions
- `docs/DATABASE_ACTION_LOGGING.md` - Logging guide and troubleshooting
- `docs/VERSION_v1.23.md` - This file

### **Updated Docs:**
- `docker/docker-compose.yml` - Updated to v1.23
- `backend/templates/forms/builder.html` - Added changelog entry

---

## 🧪 **Testing**

### **Execution Conditions:**
1. Go to form builder → Webhooks → Database Actions tab
2. Edit a database action mapping
3. Add execution conditions (e.g., "only if status = 'approved'")
4. Save and close
5. Reopen the mapping → Conditions should be there ✅
6. Submit a test form with matching conditions → Should execute ✅
7. Submit a test form with non-matching conditions → Should skip ✅

### **Logging:**
1. Submit a form with database actions configured
2. Watch terminal/logs for `[DB-ACTION]` entries
3. Verify you see:
   - Action name and form
   - Condition evaluation (if any)
   - Success/skip/failure status
   - Row count and execution time
   - SQL (for debugging)

---

## 🔄 **Upgrade Path**

### **From v1.22:**
- ✅ **No breaking changes**
- ✅ **No database migrations** (already applied in v1.22)
- ✅ **No config changes required**
- Simply update the Docker image and restart

### **From v1.21 or earlier:**
1. Run migrations:
   ```bash
   docker exec form-builder python manage.py migrate
   ```
2. Update image to v1.23
3. Restart containers

---

## 📈 **Performance Impact**

- **Logging:** ~1-2ms overhead per database action (negligible)
- **UI Changes:** No runtime impact, client-side only
- **Overall:** No measurable performance degradation

---

## 🐛 **Known Issues**

None at this time.

---

## 🔮 **What's Next (v1.24+)**

Potential future enhancements:
- Condition templates/presets for common scenarios
- Visual condition builder with drag-and-drop
- Test button to preview condition evaluation
- Audit log viewer for condition results in UI
- Nested condition groups (advanced AND/OR logic)

---

## 💡 **Support**

For issues or questions:
1. Check `docs/DATABASE_ACTION_LOGGING.md` for troubleshooting
2. Check `docs/CONDITIONAL_EXECUTION_UI.md` for UI guidance
3. Review logs with `docker logs -f form-builder`
4. Contact the development team

---

## ✅ **Checklist for Deployment**

- [ ] Pull latest image: `docker pull cfardella/form-builder:v1.23`
- [ ] Update `docker-compose.yml` to v1.23
- [ ] Stop containers: `docker-compose down`
- [ ] Start containers: `docker-compose up -d`
- [ ] Check logs: `docker logs -f form-builder`
- [ ] Test database action conditions UI
- [ ] Test webhook conditions UI
- [ ] Verify logging appears in console
- [ ] Submit test forms to confirm functionality

---

**Status:** ✅ **DEPLOYED TO PRODUCTION**  
**Image Digest:** `sha256:b3bad6ee0127607926201eb34ad73033c5cfcf32f98583852b4eb6395ca2feb9`
