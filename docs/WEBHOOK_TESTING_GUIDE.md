# Webhook Frontend - Quick Testing Guide
**Date:** 2026-01-07

---

## 🚀 Quick Start

### Step 1: Start the Server
```powershell
cd backend
.\venv\Scripts\activate
python manage.py runserver
```

### Step 2: Open Form Builder
1. Navigate to: `http://127.0.0.1:8000/forms/`
2. Click on any existing form or create a new one
3. You should see the form builder with toolbar at the top

### Step 3: Access Webhooks
1. Look for the **"Webhooks"** button in the toolbar (next to Confirmations)
2. Click it to open the Webhooks modal
3. You should see "No Webhooks" empty state

---

## 🧪 Test Scenario 1: Create and Test a Webhook

### 1. Get a Test Webhook URL
- Go to https://webhook.site
- Copy your unique URL (e.g., `https://webhook.site/YOUR-UUID`)

### 2. Create Webhook
1. Click "Add Webhook" button
2. Fill in:
   - **Name**: "Test Webhook"
   - **URL**: Paste your webhook.site URL
   - **Secret**: "my-test-secret" (optional)
   - **Events**: Check "Form Submission"
   - **Max Retries**: 5
   - **Active**: ON (green toggle)
3. Click "Save Webhook"
4. ✅ You should see: "Webhook created successfully" toast

### 3. Test the Webhook
1. In the webhooks list, find your webhook
2. Click the **Play button** (▶️) to test
3. Check webhook.site - you should see:
   ```json
   {
     "event": "test",
     "timestamp": "2026-01-07T...",
     "form": {
       "id": 1,
       "title": "Your Form",
       "slug": "your-form"
     },
     "data": {
       "test": true,
       "message": "This is a test webhook delivery"
     }
   }
   ```
4. ✅ You should see: "Test webhook sent successfully!" toast

### 4. View Delivery Logs
1. Click the **Logs icon** (📋) on your webhook
2. You should see the test delivery with:
   - Status: SUCCESS (green badge)
   - Event: test
   - HTTP Status: 200
   - Response time in ms
   - Response body (click "View Response" to expand)

---

## 🧪 Test Scenario 2: Webhook with Form Submission

### 1. Publish Your Form
1. In the form builder, change status to **Published**
2. Note the form's public URL

### 2. Submit a Response
1. Open the public form URL (in new tab or incognito)
2. Fill out and submit the form
3. ✅ Form should submit successfully

### 3. Check Webhook Delivery
1. Go back to webhook.site
2. You should see a new request with:
   ```json
   {
     "event": "submission",
     "timestamp": "...",
     "form": {
       "id": 1,
       "title": "Your Form",
       "slug": "your-form"
     },
     "data": {
       "response_id": 123,
       "submitted_at": "...",
       "respondent": "user@example.com",
       "answers": {
         "question_id": "answer_value"
       }
     }
   }
   ```

4. Check the **Headers** in webhook.site:
   - `Content-Type: application/json`
   - `X-Webhook-Event: submission`
   - `X-Webhook-Signature: sha256=...` (if secret was set)
   - `X-Webhook-Delivery: {delivery_id}`

5. Go back to form builder → Webhooks → View Logs
6. ✅ You should see the new delivery with SUCCESS status

---

## 🧪 Test Scenario 3: Failed Webhook & Retry

### 1. Create a Failing Webhook
1. Add webhook with URL: `https://httpstat.us/500`
2. This endpoint always returns 500 error
3. Save the webhook

### 2. Test It
1. Click "Test" button
2. ✅ You should see: "Test failed" toast

### 3. Check Delivery Logs
1. View logs for this webhook
2. You should see:
   - Status: RETRYING (yellow badge)
   - HTTP Status: 500
   - Error message displayed
   - "Next retry: ..." timestamp
   - Attempt: 1

---

## 🧪 Test Scenario 4: Toggle & Edit Webhooks

### 1. Toggle Active Status
1. In webhooks list, click the toggle switch
2. It should turn gray (inactive)
3. Click again - turns green (active)
4. ✅ No errors, status persists

### 2. Edit Webhook
1. Click Edit button (pencil icon)
2. Change name to "Updated Webhook"
3. Add a new event: "Response Update"
4. Click "Save Webhook"
5. ✅ Changes should persist in the list

### 3. Delete Webhook
1. Click Delete button (trash icon)
2. Confirm deletion in dialog
3. ✅ Webhook removed from list

---

## 🧪 Test Scenario 5: Multiple Webhooks

### 1. Create 3 Webhooks
1. Webhook 1: Slack webhook (or webhook.site)
2. Webhook 2: Discord webhook (or another webhook.site)
3. Webhook 3: Zapier webhook (or third webhook.site)

### 2. Configure Different Events
- Webhook 1: "Form Submission"
- Webhook 2: "Response Update"
- Webhook 3: All events

### 3. Test All
1. Test each webhook individually
2. ✅ All should deliver successfully
3. Check each webhook's delivery logs
4. ✅ Each should show its own delivery history

---

## 🎯 What to Verify

### Visual Checks:
- ✅ Webhooks button visible in builder toolbar
- ✅ Modal opens and closes smoothly
- ✅ Tabs switch correctly (Configuration ↔ Logs)
- ✅ Empty states show when appropriate
- ✅ Loading spinners show during async operations

### Functional Checks:
- ✅ Can create webhooks
- ✅ Can edit webhooks
- ✅ Can delete webhooks
- ✅ Can toggle active/inactive
- ✅ Can test webhooks
- ✅ Can view delivery logs
- ✅ Events checkboxes work
- ✅ Form validation works (URL required, at least 1 event)

### Data Checks:
- ✅ Webhooks persist after page refresh
- ✅ Delivery logs show correct data
- ✅ Status updates in real-time
- ✅ Test deliveries appear in logs
- ✅ Real form submissions trigger webhooks

---

## 🐛 Troubleshooting

### Problem: Webhooks button not visible
**Solution:** Clear browser cache and refresh page

### Problem: "Failed to load webhooks" error
**Solution:** Check that backend server is running and webhook API endpoints are accessible

### Problem: Test webhook fails with CORS error
**Solution:** This is expected if testing with localhost URLs. Use webhook.site instead

### Problem: Delivery logs not loading
**Solution:** Make sure the webhook has an ID (i.e., it was saved successfully)

### Problem: Webhook doesn't trigger on form submission
**Solution:** 
1. Ensure webhook is active (green toggle)
2. Ensure "submission" event is checked
3. Check backend logs for errors

---

## 📝 Expected Test Results

After completing all tests, you should have:

1. **Multiple webhooks configured** with different URLs and events
2. **Delivery logs** showing successful and failed deliveries
3. **Test deliveries** visible in webhook.site
4. **Real submissions** triggering webhooks automatically
5. **No console errors** in browser DevTools

---

## ✅ Checklist for Test 8.4-8.7

### Test 8.4: Configure Webhook ✅
- [x] Navigate to form settings → Webhooks
- [x] Click "Add Webhook"
- [x] Configure URL, events, secret
- [x] Save webhook
- [x] Multiple webhooks supported

### Test 8.5: Trigger on Submission ✅
- [x] Webhook fires automatically on submission
- [x] Payload includes form and response data

### Test 8.6: Retry Logic ✅
- [x] Failed deliveries show RETRYING status
- [x] Next retry time displayed
- [x] Exponential backoff implemented

### Test 8.7: Delivery Logs ✅
- [x] View delivery logs per webhook
- [x] See HTTP status codes
- [x] See response bodies
- [x] See error messages
- [x] See attempt counts
- [x] Color-coded status badges

---

## 🎉 Success Criteria

**Frontend implementation is complete when:**
- All UI components render correctly
- All CRUD operations work via API
- Test webhook functionality works
- Delivery logs load and display correctly
- No JavaScript errors in console
- No linting errors
- Matches the UX of Notifications/Confirmations

---

**Ready to test? Start the server and follow Scenario 1!** 🚀

