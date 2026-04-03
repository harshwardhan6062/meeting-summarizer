# Meeting Digest

An automated Python project that runs daily via GitHub Actions to fetch meetings from Granola and Fireflies, deduplicate them, extract insights using Claude AI, and send you a comprehensive HTML email digest.

## Features

- **Multi-source integration**: Fetches meetings from both Granola and Fireflies APIs
- **Automatic token management**: Reads fresh tokens from local Granola app installation automatically
- **Smart deduplication**: Identifies and merges duplicate meetings across sources
- **AI-powered insights**: Uses Claude AI to extract key discussion points and your personal action items
- **Beautiful email digest**: Sends HTML emails with priority-sorted action items and meeting summaries
- **Automated scheduling**: Runs daily at 6 PM IST via GitHub Actions
- **Graceful error handling**: Continues working even if one source is unavailable

## Setup Instructions

### 1. Required API Keys and Tokens

#### Anthropic API Key
1. Go to [Anthropic Console](https://console.anthropic.com/)
2. Create an account and get your API key
3. Set as `ANTHROPIC_API_KEY` secret

#### Granola Integration
The system automatically reads tokens from your local Granola app installation. **No manual token extraction needed!**

**Prerequisites:**
1. Install the [Granola desktop app](https://www.granola.ai/)
2. Log into your Granola account
3. The app will automatically refresh tokens as needed

**Token locations:**
- **macOS**: `~/Library/Application Support/Granola/supabase.json`
- **Windows**: `%APPDATA%/Granola/supabase.json`

**For CI/GitHub Actions (optional):**
If you need to run in environments without the Granola app, you can manually extract a token:
1. On your local machine, run: `python test_local.py` to view your current token
2. Set the `GRANOLA_TOKEN` environment variable (this overrides automatic reading)

**Note**: Manual tokens will expire and need periodic renewal. The automatic method is preferred.

#### Fireflies API Key
1. Log into [Fireflies.ai](https://fireflies.ai/)
2. Go to Settings → Integrations → API
3. Generate a new API key
4. Set as `FIREFLIES_API_KEY` secret

### 2. Email Configuration (Resend)

#### Set up Resend Account
1. Sign up at [Resend.com](https://resend.com/)
2. Verify your domain (or use Resend's free subdomain for testing)
3. Go to [API Keys](https://resend.com/api-keys)
4. Create a new API key with "Sending access"
5. Note: FROM_EMAIL must be from your verified domain

#### Required Email Secrets
- `RESEND_API_KEY`: Your Resend API key (starts with `re_`)
- `FROM_EMAIL`: Email from your verified domain (e.g., `digest@yourdomain.com`)
- `TO_EMAIL`: Where you want to receive digests

#### Why Resend over Gmail?
- **Better deliverability**: Professional email service designed for transactional emails
- **Easier setup**: No need for app passwords or SMTP configuration
- **More reliable**: Higher success rate than Gmail SMTP
- **Better tracking**: Delivery analytics and bounce handling

### 3. User Configuration

- `USER_NAME`: Your name as it appears in meetings
- `USER_ALIASES`: Comma-separated list of alternative names/nicknames (optional)

### 4. GitHub Secrets Setup

In your GitHub repository, go to Settings → Secrets and variables → Actions, and add the following secrets:

**Required:**
```
ANTHROPIC_API_KEY
FIREFLIES_API_KEY
USER_NAME
RESEND_API_KEY
FROM_EMAIL
TO_EMAIL
```

**Optional:**
```
GRANOLA_TOKEN      # Only needed if not using local Granola app
USER_ALIASES       # Alternative names/nicknames
```

## Usage

You can deploy meeting-digest in three ways:

### 🏠 Local Always-Running Daemon (Recommended)
Run on your local machine as a background service that triggers daily at your specified time.

### ☁️ GitHub Actions (Cloud)
Automatic daily runs using GitHub's cloud infrastructure.

### 🧪 Manual/Development Runs
One-time execution for testing or custom dates.

---

## 🏠 Local Deployment (Always Running)

### Quick Setup
```bash
# 1. Clone and setup
git clone <repository-url>
cd meeting-digest

# 2. Install dependencies  
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env with your API keys and preferences

# 4. Start the daemon
./start-scheduler.sh        # macOS/Linux
# OR
start-scheduler.bat         # Windows
```

### Configuration (.env file)
```bash
# Required
ANTHROPIC_API_KEY=your_anthropic_key
USER_NAME=Your Full Name

# Email settings (Resend)
RESEND_API_KEY=re_your_api_key
FROM_EMAIL=Meeting Digest <digest@yourdomain.com>
TO_EMAIL=your_email@gmail.com

# Schedule (local time)
DIGEST_TIME=18:00           # 6 PM daily
TIMEZONE=Asia/Kolkata       # Optional

# Optional
FIREFLIES_API_KEY=your_key  # If you use Fireflies
GRANOLA_TOKEN=your_token    # Only if not auto-reading
```

### Daemon Management
```bash
# Start daemon
python run_daemon.py start

# Check status  
python run_daemon.py status

# Stop daemon
python run_daemon.py stop

# Restart daemon
python run_daemon.py restart

# View logs
tail -f meeting-digest.log
```

### ✅ Benefits of Local Deployment
- **Always available**: No dependency on external services
- **Automatic token refresh**: Reads fresh tokens from local Granola app
- **Custom scheduling**: Set any time in your local timezone  
- **Private**: All processing happens on your machine
- **Reliable**: No GitHub Actions limits or quotas

---

## ☁️ GitHub Actions Deployment

### Automatic Daily Run
The workflow runs automatically every day at 12:30 UTC (6:00 PM IST). No action needed!

### Manual Run
1. Go to your GitHub repository
2. Click on "Actions" tab
3. Select "Daily Meeting Digest"
4. Click "Run workflow"
5. **Optional**: Enter a target date in YYYY-MM-DD format (e.g., `2025-01-20`)
   - Leave empty for today's meetings
   - Can process past dates (up to 1 year ago)
   - Can process future dates (useful for planning)
6. Click "Run workflow"

**Examples:**
- Empty field: Processes today's meetings
- `2025-01-15`: Processes meetings from January 15th, 2025
- `2025-01-25`: Processes meetings for January 25th (future date)

---

## 🧪 Manual/Development Runs

### Using .env file (Recommended)
```bash
# 1. Setup environment
cp .env.example .env
# Edit .env with your settings

# 2. Install dependencies
pip install -r requirements.txt

# 3. Test token access (optional)
python test_local.py

# 4. Run digest
python -m src.main                    # Today's meetings
TARGET_DATE="2025-01-15" python -m src.main  # Specific date

# 5. Dry run (no email)
DRY_RUN=true python -m src.main
```

### Using environment variables
```bash
# Set variables manually (if not using .env)
export ANTHROPIC_API_KEY="your-key"
export USER_NAME="Your Name"
# ... other variables

# Run
python -m src.main
```

## How It Works

1. **Fetch**: Retrieves meetings from Granola and Fireflies APIs for the target date
   - Defaults to today for automatic runs
   - Supports custom dates for manual runs (past or future)
2. **Deduplicate**: Uses time proximity, title similarity, and participant overlap to merge duplicate meetings
3. **Extract**: Claude AI analyzes each meeting to identify:
   - Key discussion points (3-7 per meeting)
   - Your personal action items with priorities and deadlines
4. **Deliver**: Sends an HTML email with:
   - Priority-sorted action items (high/medium/low)
   - Meeting summaries with discussion points
   - Source attribution and metadata
   - Clear date context (e.g., "3 days ago" or "tomorrow")

## Custom Date Use Cases

The ability to run for any date enables several useful workflows:

### **Catch-up After Time Off**
```
TARGET_DATE=2025-01-15 python -m src.main
```
Get a digest for meetings you missed while away.

### **Weekly Review**  
Run digests for each day of the previous week to review important discussions and follow up on action items.

### **Preparation for Recurring Meetings**
```
TARGET_DATE=2025-01-10 python -m src.main  
```
Review what was discussed in last week's version of the same meeting.

### **Project Timeline Review**
Generate digests for specific project milestone dates to track decisions and commitments over time.

## Email Format

The digest includes:
- **Header**: Date and summary counts with context (e.g., "3 days ago")
- **Action Items Section**: Your tasks sorted by priority with colored badges
- **Meetings Section**: Each meeting as a card with discussion points and metadata

## Troubleshooting

### Local daemon issues
- **Daemon won't start**: Check `.env` file exists and is configured
- **Scheduler stops running**: Check `meeting-digest.log` for errors
- **Wrong timezone**: Set `TIMEZONE=Your/Timezone` in `.env` file
- **Permission denied**: Make sure `start-scheduler.sh` is executable (`chmod +x`)
- **Check daemon status**: `python run_daemon.py status`

### Granola token issues
- **"Granola app not found"**: Install Granola desktop app and log in
- **"Not logged into Granola"**: Open Granola app and log into your account  
- **"Token file is corrupted"**: Log out and back into Granola app
- **"Token expired"**: Open Granola app to refresh tokens automatically
- **Test tokens**: Run `python test_local.py` to check token status

### No meetings found
- Ensure meetings exist for the target date in Granola/Fireflies
- Check that you're logged into the correct accounts
- Verify the date filtering logic matches your timezone

### Email not sending
- Verify your Resend API key is correct (starts with `re_`)
- Ensure FROM_EMAIL uses your verified domain
- Check that RESEND_API_KEY, FROM_EMAIL, and TO_EMAIL are all set
- Check Resend dashboard for delivery logs and bounces

### API errors
- Granola API is unofficial and may change; monitor for 401/403 errors
- Fireflies API has rate limits; the script includes error handling
- Claude API requires sufficient credits

### GitHub Actions issues
- For scheduled runs on GitHub Actions, you'll need to set `GRANOLA_TOKEN` manually
- Local Granola app isn't available in CI environments

## License

MIT License - feel free to modify and adapt for your needs!