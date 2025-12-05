# OAuth Setup Guide for AquaScan

## Google OAuth Setup

### Step 1: Create OAuth Credentials in Google Cloud Console

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the **Google+ API**:
   - Go to "APIs & Services" > "Library"
   - Search for "Google+ API" and enable it
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - If prompted, configure the OAuth consent screen first:
     - Choose "External" user type
     - Fill in app name: "AquaScan"
     - Add your email as support email
     - Add scopes: `email`, `profile`, `openid`
     - Add test users (your email)
   - Application type: **Web application**
   - Name: "AquaScan Web App"
   - **Authorized redirect URIs**: Add these:
     ```
     http://localhost:8501/
     http://localhost:8501
     ```
   - Click "Create"
5. Copy the **Client ID** and **Client Secret**

### Step 2: Add Credentials to Streamlit

Edit `.streamlit/secrets.toml` and add:

```toml
GOOGLE_CLIENT_ID = "your-client-id.apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET = "your-client-secret"
```

### Step 3: Restart Streamlit

```bash
streamlit run app.py
```

### Important Notes:

- **Redirect URI must match exactly**: The redirect URI in your code (`http://localhost:8501/`) must match exactly what you entered in Google Cloud Console
- **For production**: Change `localhost:8501` to your actual domain
- **Testing**: Make sure you're added as a test user in the OAuth consent screen

---

## GitHub OAuth Setup

### Step 1: Create OAuth App in GitHub

1. Go to [GitHub Developer Settings](https://github.com/settings/developers)
2. Click "New OAuth App"
3. Fill in the form:
   - **Application name**: AquaScan
   - **Homepage URL**: `http://localhost:8501`
   - **Authorization callback URL**: `http://localhost:8501/`
4. Click "Register application"
5. Copy the **Client ID**
6. Click "Generate a new client secret" and copy the **Client Secret**

### Step 2: Add Credentials to Streamlit

Edit `.streamlit/secrets.toml` and add:

```toml
GITHUB_CLIENT_ID = "your-github-client-id"
GITHUB_CLIENT_SECRET = "your-github-client-secret"
```

### Step 3: Restart Streamlit

```bash
streamlit run app.py
```

### Important Notes:

- **Callback URL must match**: The callback URL in GitHub must match `http://localhost:8501/`
- **For production**: Update the callback URL to your production domain

---

## Troubleshooting

### Error: "Missing required parameter: redirect_uri"

**Solution**: Make sure the redirect URI in Google Cloud Console matches exactly:
- `http://localhost:8501/` (with trailing slash)
- OR `http://localhost:8501` (without trailing slash)

The code uses `http://localhost:8501/` (with trailing slash).

### Error: "redirect_uri_mismatch"

**Solution**: 
1. Check Google Cloud Console > Credentials > Your OAuth Client
2. Verify the redirect URI is listed exactly as: `http://localhost:8501/`
3. Make sure there are no extra spaces or typos

### OAuth Not Working?

1. **Check secrets file**: Verify `.streamlit/secrets.toml` has correct credentials
2. **Restart Streamlit**: After changing secrets, restart the app
3. **Check browser console**: Look for JavaScript errors
4. **Use demo login**: If OAuth isn't working, use the demo login feature (no setup required)

---

## Demo Login (No OAuth Required)

You can use the app without OAuth setup:
- Click "Demo Login" on the login page
- Enter any email (e.g., `admin@bmc.gov.in` for admin)
- No password required
- Works immediately without any configuration

This is perfect for testing and development!

