# Cascading Filter Issue - Root Cause & Fix

**Date:** 2026-01-12  
**Version:** v1.20  
**Issue:** "Filter by Question" dropdown changes not saving for text_short fields

## Problem Summary

When configuring cascading text fields:
- ✅ **Q938** - First text_short field configured with parent_question_id saves correctly
- ❌ **Q939** - Changing parent_question_id from 709 → 937 doesn't save
- ❌ **Q940** - Changing parent_question_id from 709 → 937 doesn't save

## Root Cause

**Missing `markQuestionDirty()` call in text_short parent_question_id dropdown handler**

### Dynamic Dropdown (Working Correctly)
```javascript
// Line 1657
<select x-model="selectedQuestion.config.parent_question_id" 
        @change="markQuestionDirty(selectedQuestion); saveForm()">
```

### Text_Short (Bug)
```javascript
// Line 1997 - BEFORE FIX
<select x-model="selectedQuestion.config.parent_question_id" 
        @change="saveForm()">  <!-- ❌ MISSING markQuestionDirty() -->
```

## The Fix (v1.20)

Added `markQuestionDirty()` call to text_short parent_question_id dropdown:

```javascript
// Line 1997 - AFTER FIX
<select x-model="selectedQuestion.config.parent_question_id" 
        @change="console.log('🔄 [Parent Change] parent_question_id changed to:', selectedQuestion.config.parent_question_id, 'Q:', selectedQuestion.id || selectedQuestion._tempId); 
                markQuestionDirty(selectedQuestion); 
                console.log('📋 [Dirty Set] After marking:', Array.from(dirtyQuestions)); 
                saveForm()">
```

**What this does:**
1. Logs parent_question_id change for debugging
2. **Marks question as dirty** so it will be included in save
3. Shows dirty set contents after marking
4. Triggers save

## Why It Failed

The app uses **dirty tracking optimization** (added 2026-01-10) to only save modified questions instead of all questions:

```javascript
// Only update questions marked as dirty
const dirtyExistingQuestions = existingQuestions.filter(q => {
    const questionId = q.id || q._tempId;
    return this.dirtyQuestions.has(questionId);  // ← Question must be in Set
});
```

Without `markQuestionDirty()`:
- Question is not added to `dirtyQuestions` Set
- Filter excludes the question from save
- Changes are lost

## Debug Output (v1.20)

When you change the "Filter by Question" dropdown, you'll now see:

```
🔄 [Parent Change] parent_question_id changed to: 937 Q: 939
🔧 [Dirty Tracking] Marking Q939 as dirty. Question: {...}
📋 [Dirty Set] After marking: [939]
📋 [Save Start] dirtyQuestions at save start: [939]
🔍 [Dirty Check] Q939: isDirty=true, config.datasource_column=organisation_name
⏱️ [Performance] ➤ 12 existing questions (1 dirty, will update)
```

## Deployment

```bash
ssh carlo.fardella@10.187.128.17
cd /share/Container/form-builder/docker

# Pull v1.20
docker pull cfardella/form-builder:v1.20

# Update compose
sed -i 's/v1.19/v1.20/g' docker-compose.yml

# Restart
docker-compose down
docker-compose up -d
```

## Testing

1. Open form builder
2. Select Q939 (currently has parent_question_id: 709)
3. Change "Filter by Question" dropdown from the old parent to Q937
4. Check browser console - you should see `🔄 [Parent Change]` logs
5. Reload page - parent_question_id should now be 937 ✅

## Related Issues Fixed

This same pattern existed in multiple places but only text_short was missing the call:
- ✅ Dynamic dropdown "Filter by Question" - already had `markQuestionDirty()`
- ✅ Datasource column selector - already had `markQuestionDirty()`
- ✅ All other config dropdowns - already had `markQuestionDirty()`
- ❌ **Text_short "Filter by Question"** - FIXED in v1.20

---

**Status:** ✅ Fixed in v1.20  
**Next:** Deploy and verify cascading works for all text_short fields
