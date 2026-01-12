# QNAP Deployment - Datasource Column Issue Debugging

**Date:** 2026-01-12  
**Version:** v1.19  
**Issue:** Datasource column selections not saving after the first field

## Problem Description

On the QNAP deployment, when selecting a datasource column filter:
- ✅ **First field** - datasource column saves correctly
- ❌ **Subsequent fields** - datasource column selections don't save

Console log shows: `⏱️ [Performance] ➤ 12 existing questions (0 dirty, will update)`

This indicates that the dirty tracking system is NOT detecting when datasource columns change.

## Debugging Added in v1.19

### Frontend Debugging (`backend/templates/forms/builder.html`)

1. **Datasource Column Change Event**
   ```javascript
   @change="console.log('🔄 [Column Change] datasource_column changed to:', ...); 
           markQuestionDirty(selectedQuestion); 
           console.log('📋 [Dirty Set] After marking:', Array.from(dirtyQuestions)); 
           saveForm()"
   ```
   - Logs the new column value and question ID
   - Shows dirty set immediately after marking

2. **Enhanced markQuestionDirty()**
   ```javascript
   markQuestionDirty(question) {
       console.log(`🔧 [Dirty Tracking] Marking Q${questionId} as dirty. Question:`, {
           id: question.id,
           _tempId: question._tempId,
           type: question.type,
           label: question.label,
           datasource_column: question.config?.datasource_column,
           config: question.config
       });
       this.dirtyQuestions.add(questionId);
       console.log(`📋 [Dirty Set] After add - dirtyQuestions:`, Array.from(this.dirtyQuestions));
   }
   ```
   - Logs full question state including config
   - Shows dirty set before and after adding

3. **Save Start Logging**
   ```javascript
   async saveForm() {
       console.log('📋 [Save Start] dirtyQuestions at save start:', Array.from(this.dirtyQuestions));
       ...
   }
   ```
   - Shows which questions are marked dirty when save begins

4. **Dirty Filter Logging**
   ```javascript
   console.log(`🔍 [Dirty Check] dirtyQuestions Set before filtering:`, Array.from(this.dirtyQuestions));
   console.log(`🔍 [Dirty Check] existingQuestions IDs:`, existingQuestions.map(q => q.id || q._tempId));
   
   const dirtyExistingQuestions = existingQuestions.filter(q => {
       const questionId = q.id || q._tempId;
       const isDirty = this.dirtyQuestions.has(questionId);
       console.log(`🔍 [Dirty Check] Q${questionId}: isDirty=${isDirty}, config.datasource_column=${q.config?.datasource_column}`);
       return isDirty;
   });
   ```
   - Shows dirty set contents before filtering
   - Logs each question's dirty status and datasource_column value

### Backend Debugging (`backend/apps/forms/views.py`)

1. **Request Data Logging**
   ```python
   def update(self, request, pk=None, ...):
       logger.info(f"🔄 [Question Update] Q{pk} - Received data: {request.data}")
       logger.info(f"🔍 [Question Update] Q{pk} - Config in request: {request.data.get('config', {})}")
       logger.info(f"🔍 [Question Update] Q{pk} - datasource_column: {request.data.get('config', {}).get('datasource_column')}")
   ```
   - Logs complete request data
   - Specifically shows config and datasource_column values

2. **Post-Save Logging**
   ```python
   question.refresh_from_db()
   logger.info(f"✅ [Question Update] Q{pk} - After save config: {question.config}")
   logger.info(f"✅ [Question Update] Q{pk} - After save datasource_column: {question.config.get('datasource_column')}")
   ```
   - Confirms what was actually saved to database
   - Verifies datasource_column persisted correctly

## Deployment Steps

1. **Update on QNAP**
   ```bash
   ssh carlo.fardella@10.187.128.17
   cd /share/Container/form-builder/docker
   
   # Pull new image
   docker pull cfardella/form-builder:v1.19
   
   # Update docker-compose.yml
   sed -i 's/v1.18/v1.19/g' docker-compose.yml
   
   # Restart
   docker-compose down
   docker-compose up -d
   ```

2. **Test the Issue**
   - Open form builder
   - Select a text_short field
   - Choose datasource and column
   - Select ANOTHER text_short field
   - Choose datasource and different column
   - Check browser console for debug output

3. **Expected Debug Output**

   **When changing datasource column:**
   ```
   🔄 [Column Change] datasource_column changed to: department_name Q: 940
   🔧 [Dirty Tracking] Marking Q940 as dirty. Question: {...}
   📋 [Dirty Set] After marking: [940]
   📋 [Save Start] dirtyQuestions at save start: [940]
   🔍 [Dirty Check] dirtyQuestions Set before filtering: [940]
   🔍 [Dirty Check] Q940: isDirty=true, config.datasource_column=department_name
   ```

   **Backend logs** (check with `docker logs form-builder`):
   ```
   🔄 [Question Update] Q940 - Received data: {...}
   🔍 [Question Update] Q940 - datasource_column: department_name
   ✅ [Question Update] Q940 - After save datasource_column: department_name
   ```

## Possible Root Causes

Based on the debugging output, we'll be able to identify:

1. **Frontend Issue: Question not marked dirty**
   - If `markQuestionDirty()` is not called
   - If question ID is missing/invalid

2. **Frontend Issue: Dirty set cleared prematurely**
   - If dirty set shows empty at save start but was populated earlier
   - Something is clearing `dirtyQuestions` Set

3. **Frontend Issue: ID mismatch**
   - If question ID in dirty set doesn't match question ID being saved
   - Type mismatch (string vs number)

4. **Backend Issue: Config not received**
   - Request data doesn't contain config or datasource_column
   - Frontend isn't sending the update

5. **Backend Issue: Config not saved**
   - Request data has config but database doesn't reflect it
   - Serializer or model save issue

## Next Steps

After deploying v1.19 and collecting debug output:
1. Copy all console logs when reproducing the issue
2. Copy backend logs: `docker logs form-builder | grep "Question Update"`
3. Share logs to identify exact failure point
4. Implement targeted fix based on root cause

---

**Status:** Debugging in progress with v1.19
**Next Version:** v1.20 will contain the actual fix once root cause is identified
