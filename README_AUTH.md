# AquaScan - Authentication & Authorization Setup

## Overview

AquaScan now includes:
- ✅ Google and GitHub OAuth authentication
- ✅ Secure session management
- ✅ Role-based access control (Admin/BMC and User/Citizen)
- ✅ Email and API notifications to BMC
- ✅ Admin dashboard for viewing all notifications

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure OAuth (Optional)

For Google and GitHub login, create `.streamlit/secrets.toml`:

```bash
mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Then edit `.streamlit/secrets.toml` with your credentials:

#### Google OAuth Setup:
1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Create OAuth 2.0 Client ID
3. Add authorized redirect URI: `http://localhost:8501/` (or your domain)
4. Copy Client ID and Secret to `secrets.toml`

#### GitHub OAuth Setup:
1. Go to [GitHub Developer Settings](https://github.com/settings/developers)
2. Create a new OAuth App
3. Set Authorization callback URL: `http://localhost:8501/` (or your domain)
4. Copy Client ID and Secret to `secrets.toml`

### 3. Configure Email Notifications (Optional)

For BMC email notifications, add to `.streamlit/secrets.toml`:

```toml
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "your-email@gmail.com"
SMTP_PASSWORD = "your-app-password"  # Use App Password for Gmail
BMC_EMAIL = "pollution@bmc.gov.in"
```

**Note:** For Gmail, you need to:
1. Enable 2-factor authentication
2. Generate an [App Password](https://myaccount.google.com/apppasswords)
3. Use the app password (not your regular password)

### 4. Run the App

```bash
streamlit run app.py
```

## User Roles

### 👤 User (Citizen)
- Can upload images and detect waste
- Can notify BMC of pollution
- Can view their own detection results
- **Default role for new users**

### 👑 Admin (BMC Staff)
- All User permissions
- View all pollution notifications
- Access admin dashboard
- Manage users
- **Default admin:** `admin@bmc.gov.in` (created automatically)

## Login Methods

### 1. OAuth Login (Google/GitHub)
- Click "Login with Google" or "Login with GitHub"
- First-time users are automatically created as "User" role
- Sessions last 24 hours

### 2. Demo Login
- Use any email address
- No password required (for demo purposes)
- Users are created automatically

## Admin Features

### Accessing Admin Dashboard
1. Login as admin (`admin@bmc.gov.in` via demo login)
2. Click "📊 View All Notifications" in sidebar
3. View all pollution reports and statistics

### Admin Capabilities
- **Notifications Tab:** View all pollution alerts with statistics
- **User Management Tab:** View all registered users

## Notification System

### How It Works
1. When waste is detected, click "📢 Notify BMC"
2. System attempts to send:
   - **Email** to BMC (if configured)
   - **API webhook** (if configured)
   - **CSV log** (always saved to `bmc_notifications.csv`)

### Notification Content
Each notification includes:
- Timestamp
- Location
- Waste count and types
- Reporter name
- Status (Sent/Queued)

## File Structure

```
AquaScan/
├── app.py                 # Main application
├── auth.py                # Authentication module
├── notifications.py       # Notification system
├── users.json            # User database (auto-created)
├── sessions.json         # Session database (auto-created)
├── bmc_notifications.csv # Notification log (auto-created)
├── requirements.txt      # Python dependencies
└── .streamlit/
    └── secrets.toml      # Configuration (create this)
```

## Security Notes

⚠️ **For Production:**
1. Use proper password hashing (bcrypt) instead of SHA256
2. Store secrets securely (environment variables, secret management)
3. Use HTTPS for OAuth redirects
4. Implement rate limiting
5. Add CSRF protection
6. Use database instead of JSON files for users/sessions

## Troubleshooting

### OAuth Not Working
- Check redirect URI matches exactly in OAuth provider settings
- Verify Client ID and Secret in `secrets.toml`
- Check browser console for errors

### Email Not Sending
- Verify SMTP credentials in `secrets.toml`
- For Gmail, use App Password (not regular password)
- Check firewall/network allows SMTP connections

### Can't Access Admin
- Default admin email: `admin@bmc.gov.in`
- Use demo login with this email
- Check `users.json` to verify role is "admin"

## Next Steps

1. **Set up OAuth credentials** for production
2. **Configure email** for BMC notifications
3. **Customize admin dashboard** as needed
4. **Add more roles** if required (modify `auth.py`)

## Support

For issues or questions, check:
- Streamlit documentation: https://docs.streamlit.io
- OAuth setup guides for Google/GitHub
- Email configuration for your SMTP provider

