# Website Form → n8n AI Agent → Google Sheets
## Complete Setup Guide

This guide walks you through connecting your Laravel contact form to n8n with AI processing and Google Sheets storage.

---

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Website Form   │────▶│  Laravel API    │────▶│   n8n Webhook   │────▶│  Google Sheets  │
│  (Frontend)     │     │  (Backend)      │     │  (AI Agent)     │     │  (Storage)      │
└─────────────────┘     └─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │  Error Logging  │
                        │  + Retry Queue  │
                        └─────────────────┘
```

---

## Step 1: Laravel Setup (Your Website)

### 1.1 Copy Controller File

Copy `laravel/app/Http/Controllers/WebhookController.php` to your Laravel project:

```bash
cp WebhookController.php /path/to/your/laravel/app/Http/Controllers/
```

### 1.2 Add Routes

Add to your `routes/api.php`:

```php
use App\Http\Controllers\WebhookController;

Route::post('/webhook/contact-form', [WebhookController::class, 'handleContactForm'])
    ->middleware(['throttle:60,1'])
    ->name('webhook.contact-form');

Route::get('/webhook/health', [WebhookController::class, 'healthCheck'])
    ->name('webhook.health');
```

### 1.3 Update Config

Add to your `config/services.php`:

```php
'n8n' => [
    'webhook_url' => env('N8N_WEBHOOK_URL'),
    'webhook_secret' => env('N8N_WEBHOOK_SECRET'),
],
```

### 1.4 Update .env

```env
N8N_WEBHOOK_URL=https://your-n8n-instance.com/webhook/contact-form
N8N_WEBHOOK_SECRET=your-secure-secret-key
```

### 1.5 Clear Config Cache

```bash
php artisan config:clear
php artisan config:cache
```

---

## Step 2: n8n Setup

### 2.1 Import Workflow

1. Open your n8n instance
2. Go to **Workflows** → **Import from File**
3. Select `n8n/contact-form-ai-workflow.json`
4. The workflow will be imported with all nodes

### 2.2 Configure Credentials

#### OpenAI API (for AI Agent)
1. Go to **Settings** → **Credentials**
2. Click **Add Credential** → **OpenAI API**
3. Enter your OpenAI API key
4. Save and note the credential ID

#### Google Sheets OAuth2
1. Click **Add Credential** → **Google Sheets OAuth2 API**
2. Follow the OAuth flow to connect your Google account
3. Grant access to Google Sheets
4. Save and note the credential ID

### 2.3 Update Workflow Nodes

1. Open the imported workflow
2. Click on **AI Lead Processor** node:
   - Select your OpenAI credential
3. Click on **Save to Google Sheets** node:
   - Select your Google Sheets credential
   - Enter your Google Sheet ID (from the sheet URL)
   - Verify sheet name is "Leads"

### 2.4 Activate Webhook

1. Click on **Webhook Trigger** node
2. Copy the **Production URL** (e.g., `https://your-n8n.com/webhook/contact-form`)
3. This URL goes in your Laravel `.env` as `N8N_WEBHOOK_URL`

### 2.5 Test the Workflow

1. Click **Execute Workflow** (manual test)
2. Send a test request to the webhook URL:

```bash
curl -X POST https://your-n8n.com/webhook/contact-form \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: your-secret" \
  -d '{
    "submission_id": "TEST-001",
    "timestamp": "2024-01-15T10:30:00Z",
    "form_data": {
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "+1234567890",
      "company": "Test Company",
      "message": "I am interested in your services. Please contact me."
    },
    "metadata": {
      "source": "website",
      "ip_address": "192.168.1.1"
    }
  }'
```

3. Verify data appears in Google Sheets

### 2.6 Activate Workflow

Once testing is complete:
1. Toggle **Active** switch ON
2. Workflow now processes submissions in real-time

---

## Step 3: Google Sheets Setup

### 3.1 Create Spreadsheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create new spreadsheet: **"Lead Submissions"**
3. Rename Sheet1 to **"Leads"**

### 3.2 Add Headers (Row 1)

Add these column headers:

| A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Submission ID | Timestamp | Name | Email | Phone | Company | Message | Source | Lead Score | Category | Priority | Tags | AI Summary | Recommended Action | Sentiment | Processed At | Status | Notes |

### 3.3 Get Sheet ID

From URL: `https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/edit`

Copy `YOUR_SHEET_ID_HERE` and use it in the n8n Google Sheets node.

### 3.4 Optional: Add Conditional Formatting

See `google-sheets/sheet-template.md` for formatting suggestions.

---

## Step 4: Testing the Full Pipeline

### 4.1 Test from Laravel

```bash
# Test the health endpoint
curl https://your-website.com/api/webhook/health

# Expected response:
# {"status":"healthy","timestamp":"2024-01-15T10:30:00Z","n8n_configured":true}
```

### 4.2 Test Form Submission

```bash
curl -X POST https://your-website.com/api/webhook/contact-form \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Smith",
    "email": "jane@example.com",
    "phone": "+1987654321",
    "company": "ABC Corp",
    "message": "We need urgent help with our project. Budget is $50,000.",
    "source": "google"
  }'
```

### 4.3 Verify Full Flow

1. ✅ Laravel returns success response with submission_id
2. ✅ n8n workflow execution shows in execution history
3. ✅ AI Agent processes and enriches the data
4. ✅ New row appears in Google Sheets with all fields populated

---

## Troubleshooting

### Form submission returns error

**Check Laravel logs:**
```bash
tail -f storage/logs/laravel.log | grep -i webhook
```

**Common issues:**
- `N8N_WEBHOOK_URL` not set in .env
- Config cache not cleared
- n8n workflow not active

### Data not appearing in Google Sheets

**Check n8n execution history:**
1. Go to n8n → Executions
2. Find failed execution
3. Check error message

**Common issues:**
- Google Sheets credential expired (re-authorize)
- Sheet ID incorrect
- Sheet name doesn't match ("Leads")
- Column mapping mismatch

### AI Agent not processing correctly

**Check OpenAI:**
- API key valid and has credits
- Model selected correctly (gpt-4o-mini recommended)
- Rate limits not exceeded

**Adjust prompt:**
- Edit the AI Lead Processor node
- Modify the system prompt for better results

### Duplicate submissions

The Laravel controller includes duplicate detection (5-minute window). If you see duplicates:
- Check if cache driver is configured correctly
- Increase the deduplication window if needed

---

## Monitoring & Maintenance

### Health Checks

Set up monitoring to ping these endpoints:

```
GET https://your-website.com/api/webhook/health
```

### Log Monitoring

Monitor these log patterns:
- `Form submission sent to n8n successfully` - Success
- `Failed to send form submission to n8n` - Failure (check retry queue)
- `Duplicate form submission detected` - User double-clicked

### n8n Monitoring

1. Enable email notifications for failed executions
2. Set up execution timeout alerts
3. Monitor API usage (OpenAI, Google Sheets)

---

## Security Considerations

1. **Webhook Secret**: Always use `X-Webhook-Secret` header
2. **Rate Limiting**: 60 requests/minute limit is applied
3. **Input Validation**: All inputs are validated and sanitized
4. **HTTPS**: Ensure all endpoints use HTTPS
5. **IP Filtering**: Optionally whitelist n8n server IPs

---

## Files Included

```
project/
├── laravel/
│   ├── app/Http/Controllers/WebhookController.php
│   ├── app/Jobs/WebhookRetryJob.php
│   ├── routes/api.php
│   ├── config/services.php
│   ├── resources/views/contact-form.blade.php
│   └── .env.example
├── n8n/
│   ├── contact-form-ai-workflow.json (Full AI workflow)
│   └── simple-workflow-no-ai.json (Basic version)
├── google-sheets/
│   └── sheet-template.md
└── docs/
    └── SETUP-GUIDE.md (this file)
```

---

## Support

For issues with this integration:
1. Check the troubleshooting section above
2. Review Laravel logs and n8n execution history
3. Test each component individually
4. Verify all credentials are current

---

*Created for Laravel/PHP + n8n + Google Sheets webhook automation*
