# Column Selector Implementation for Multi-Column Datasources

## Overview
Add column selector UI for text_short fields when using datasources with `return_all_columns=true`.

## Location
In `builder.html`, after the datasource selector for text_short fields (around line 1700), add:

## Code to Add

```html
<!-- Column Selector (for return_all_columns datasources) -->
<div x-show="selectedQuestion.config.datasource_id && getSelectedDatasource()?.return_all_columns" 
     class="mt-4">
    <label class="block text-sm font-medium text-gray-700 mb-2">
        Data Column to Use
        <span class="text-xs font-normal text-gray-500 ml-1">(Required)</span>
    </label>
    
    <div x-data="{
        availableColumns: [],
        loadingColumns: false,
        
        async fetchColumns() {
            this.loadingColumns = true;
            const dsId = selectedQuestion.config.datasource_id;
            if (!dsId) {
                this.availableColumns = [];
                this.loadingColumns = false;
                return;
            }
            
            try {
                const response = await fetch(`/api/datasources/${dsId}/preview/`, {
                    credentials: 'include'
                });
                const data = await response.json();
                
                if (data.success && data.data && data.data.length > 0) {
                    // Extract column names from first row's data object
                    const firstRow = data.data[0];
                    if (firstRow.data) {
                        this.availableColumns = Object.keys(firstRow.data).sort();
                        console.log(`📊 [Columns] Fetched ${this.availableColumns.length} columns from DS${dsId}`);
                    } else {
                        console.warn(`⚠️ [Columns] No 'data' object in preview for DS${dsId}`);
                        this.availableColumns = [];
                    }
                } else {
                    console.warn(`⚠️ [Columns] No preview data for DS${dsId}`);
                    this.availableColumns = [];
                }
            } catch (error) {
                console.error(`❌ [Columns] Failed to fetch columns for DS${dsId}:`, error);
                this.availableColumns = [];
            }
            
            this.loadingColumns = false;
        }
    }"
    x-init="fetchColumns()"
    @datasource-changed.window="if ($event.detail.questionId === selectedQuestion.id) { fetchColumns(); }">
        
        <!-- Loading -->
        <div x-show="loadingColumns" class="text-sm text-gray-500 py-2">
            Loading columns...
        </div>
        
        <!-- Column selector -->
        <div x-show="!loadingColumns && availableColumns.length > 0">
            <select x-model="selectedQuestion.config.datasource_column" 
                    @change="saveForm()"
                    class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500">
                <option value="">Select a column...</option>
                <template x-for="col in availableColumns" :key="col">
                    <option :value="col" x-text="col"></option>
                </template>
            </select>
            
            <p class="text-xs text-gray-500 mt-1">
                Choose which column from the datasource to populate this field with.
            </p>
        </div>
        
        <!-- No columns warning -->
        <div x-show="!loadingColumns && availableColumns.length === 0" 
             class="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
            <div class="flex items-start gap-2">
                <svg class="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
                </svg>
                <div class="text-sm text-yellow-800">
                    <p class="font-medium">Unable to fetch columns</p>
                    <p class="mt-1">The datasource may not have any data yet, or there was an error fetching the preview.</p>
                </div>
            </div>
        </div>
    </div>
</div>
```

## Integration Steps

1. **Find the insertion point**: Search for "Auto-fill from Datasource (for text_short)" in builder.html
2. **Insert after datasource selector**: Add the column selector div after the datasource dropdown and info box
3. **Update datasource change handler**: Dispatch event when datasource changes
4. **Test**: Verify column selector appears when `return_all_columns=true` datasource is selected

## Modified Functions Needed

### Update `onDatasourceSelected()` function:
```javascript
function onDatasourceSelected() {
    // Existing logic...
    
    // Dispatch event for column selector
    if (selectedQuestion.config.datasource_id) {
        window.dispatchEvent(new CustomEvent('datasource-changed', {
            detail: { questionId: selectedQuestion.id }
        }));
    }
}
```

## Database Updates Needed

To enable this feature for an existing datasource:

```sql
-- Enable return_all_columns for employee datasource
UPDATE datasources_datasource 
SET return_all_columns = 1 
WHERE id = 7;

-- Verify
SELECT id, name, return_all_columns FROM datasources_datasource WHERE id = 7;
```

## Public Form Updates

The public form already handles the `data` object in datasource options. We need to update `autoFillTextField()` to use the specific column:

```javascript
// In public.html, update autoFillTextField() method
async autoFillTextField(q, parentValue) {
    // ... existing fetch logic ...
    
    if (data.success && data.data) {
        const results = data.data;
        
        if (results.length === 0) {
            this.answers[q.id] = '';
        } else {
            const firstResult = results[0];
            let value = '';
            
            // Check if specific column is configured
            if (q.config?.datasource_column && firstResult.data) {
                // Use specific column from data object
                value = firstResult.data[q.config.datasource_column] || '';
                console.log(`✅ [Auto-fill Q${q.id}] Using column "${q.config.datasource_column}": "${value}"`);
            } else {
                // Fall back to value field
                value = firstResult.value || firstResult.label;
                console.log(`✅ [Auto-fill Q${q.id}] Using value field: "${value}"`);
            }
            
            this.answers[q.id] = value;
        }
    }
}
```

## Next Steps

1. Implement column selector in builder.html
2. Update public.html autoFillTextField() logic
3. Test with multi-column datasource
4. Document usage in user guide
