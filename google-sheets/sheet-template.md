# Google Sheets Template for Lead Storage

## Sheet Structure

Create a new Google Sheet with the name **"Lead Submissions"** and set up the following columns:

### Sheet Name: "Leads"

| Column | Header Name | Format | Description |
|--------|-------------|--------|-------------|
| A | Submission ID | Plain text | Unique ID (e.g., LEAD-A1B2C3D4) |
| B | Timestamp | Date/Time | When form was submitted |
| C | Name | Plain text | Contact name |
| D | Email | Plain text | Contact email |
| E | Phone | Plain text | Phone number |
| F | Company | Plain text | Company name |
| G | Message | Plain text | Full message content |
| H | Source | Plain text | Traffic source |
| I | Lead Score | Number | AI-assigned score (1-10) |
| J | Category | Plain text | Hot/Warm/Cold Lead, etc. |
| K | Priority | Plain text | High/Medium/Low |
| L | Tags | Plain text | Comma-separated tags |
| M | AI Summary | Plain text | Brief AI summary |
| N | Recommended Action | Plain text | What to do next |
| O | Sentiment | Plain text | positive/neutral/negative |
| P | Processed At | Date/Time | When AI processed it |
| Q | Status | Plain text | New/Contacted/Qualified/Closed |
| R | Notes | Plain text | Manual notes |

## Quick Setup Steps

1. **Create Google Sheet**
   - Go to [sheets.google.com](https://sheets.google.com)
   - Create new spreadsheet named "Lead Submissions"
   - Rename first sheet to "Leads"

2. **Add Headers**
   Copy this row as your header:
   ```
   Submission ID | Timestamp | Name | Email | Phone | Company | Message | Source | Lead Score | Category | Priority | Tags | AI Summary | Recommended Action | Sentiment | Processed At | Status | Notes
   ```

3. **Format Columns**
   - Select column B (Timestamp) → Format → Number → Date time
   - Select column P (Processed At) → Format → Number → Date time
   - Select column I (Lead Score) → Format → Number → Number

4. **Get Sheet ID**
   - Look at URL: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`
   - Copy the SHEET_ID_HERE portion
   - Use this in n8n Google Sheets node

5. **Enable API Access**
   - Go to Google Cloud Console
   - Enable Google Sheets API
   - Create OAuth credentials for n8n

## Conditional Formatting Suggestions

### Priority Column (K)
- High → Red background
- Medium → Yellow background  
- Low → Green background

### Lead Score Column (I)
- 8-10 → Green (Hot lead)
- 5-7 → Yellow (Warm lead)
- 1-4 → Red (Cold lead)

### Category Column (J)
- Hot Lead → Green
- Warm Lead → Yellow
- Cold Lead → Orange
- Spam/Invalid → Red

## Data Validation Rules

### Status Column (Q)
Create dropdown with values:
- New
- Contacted
- Qualified
- Converted
- Lost
- Spam

### Priority Column (K)
Create dropdown with values:
- High
- Medium
- Low
