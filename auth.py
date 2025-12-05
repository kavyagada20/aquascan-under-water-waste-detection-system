"""
Authentication and Authorization Module for AquaScan
Supports Google and GitHub OAuth, session management, and role-based access control
"""

import streamlit as st
import json
import hashlib
import secrets
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import requests
from urllib.parse import urlencode

# Paths
ROOT = Path(__file__).resolve().parent
USERS_DB = ROOT / "users.json"
SESSIONS_DB = ROOT / "sessions.json"

# OAuth Configuration (Set these in .streamlit/secrets.toml)
# Handle missing secrets file gracefully
try:
    _secrets = st.secrets
    GOOGLE_CLIENT_ID = _secrets.get("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = _secrets.get("GOOGLE_CLIENT_SECRET", "")
    GITHUB_CLIENT_ID = _secrets.get("GITHUB_CLIENT_ID", "")
    GITHUB_CLIENT_SECRET = _secrets.get("GITHUB_CLIENT_SECRET", "")
except (FileNotFoundError, AttributeError, KeyError, RuntimeError):
    # Secrets file doesn't exist or Streamlit not initialized - use defaults
    GOOGLE_CLIENT_ID = ""
    GOOGLE_CLIENT_SECRET = ""
    GITHUB_CLIENT_ID = ""
    GITHUB_CLIENT_SECRET = ""

# Roles
ROLE_ADMIN = "admin"  # BMC staff
ROLE_USER = "user"    # Citizens

def load_json_file(filepath: Path, default: dict = None) -> dict:
    """Load JSON file, return default if not exists."""
    if default is None:
        default = {}
    if filepath.exists():
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return default
    return default

def save_json_file(filepath: Path, data: dict):
    """Save data to JSON file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_users() -> dict:
    """Load users database."""
    users_data = load_json_file(USERS_DB, {
        "users": {},
        "roles": {}
    })
    
    # Create default admin user if no users exist
    if not users_data["users"]:
        admin_email = "admin@bmc.gov.in"
        admin_id = hashlib.md5(admin_email.encode()).hexdigest()
        users_data["users"][admin_id] = {
            "email": admin_email,
            "name": "BMC Admin",
            "role": ROLE_ADMIN,
            "provider": "local",
            "created_at": datetime.now().isoformat()
        }
        users_data["roles"][admin_id] = ROLE_ADMIN
        save_users(users_data)
    
    return users_data

def save_users(data: dict):
    """Save users database."""
    save_json_file(USERS_DB, data)

def get_sessions() -> dict:
    """Load sessions database."""
    return load_json_file(SESSIONS_DB, {"sessions": {}})

def save_sessions(data: dict):
    """Save sessions database."""
    save_json_file(SESSIONS_DB, data)

def generate_session_token() -> str:
    """Generate a secure session token."""
    return secrets.token_urlsafe(32)

def hash_password(password: str) -> str:
    """Hash password (simple hash for demo - use bcrypt in production)."""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    return hash_password(password) == hashed

def create_session(user_id: str, role: str) -> str:
    """Create a new session and return token."""
    token = generate_session_token()
    sessions = get_sessions()
    sessions["sessions"][token] = {
        "user_id": user_id,
        "role": role,
        "created_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(hours=24)).isoformat()
    }
    save_sessions(sessions)
    return token

def get_session(token: str) -> Optional[dict]:
    """Get session by token, return None if expired or invalid."""
    sessions = get_sessions()
    if token not in sessions["sessions"]:
        return None
    
    session = sessions["sessions"][token]
    expires_at = datetime.fromisoformat(session["expires_at"])
    
    if datetime.now() > expires_at:
        # Session expired, remove it
        del sessions["sessions"][token]
        save_sessions(sessions)
        return None
    
    return session

def delete_session(token: str):
    """Delete a session."""
    sessions = get_sessions()
    if token in sessions["sessions"]:
        del sessions["sessions"][token]
        save_sessions(sessions)

def get_user_by_email(email: str) -> Optional[dict]:
    """Get user by email."""
    users_data = get_users()
    for user_id, user in users_data["users"].items():
        if user.get("email") == email:
            return {"id": user_id, **user}
    return None

def create_user(email: str, name: str, role: str = ROLE_USER, provider: str = "local") -> str:
    """Create a new user and return user ID."""
    users_data = get_users()
    user_id = hashlib.md5(email.encode()).hexdigest()
    
    if user_id in users_data["users"]:
        return user_id  # User already exists
    
    users_data["users"][user_id] = {
        "email": email,
        "name": name,
        "role": role,
        "provider": provider,
        "created_at": datetime.now().isoformat()
    }
    users_data["roles"][user_id] = role
    save_users(users_data)
    return user_id

def update_user_role(user_id: str, role: str):
    """Update user role (admin only)."""
    users_data = get_users()
    if user_id in users_data["users"]:
        users_data["users"][user_id]["role"] = role
        users_data["roles"][user_id] = role
        save_users(users_data)

def authenticate_google(code: str, redirect_uri: str) -> Optional[dict]:
    """Authenticate with Google OAuth."""
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return None
    
    # Exchange code for token
    token_url = "https://oauth2.googleapis.com/token"
    token_data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code"
    }
    
    try:
        response = requests.post(token_url, data=token_data, timeout=10)
        if response.status_code != 200:
            # Log error for debugging
            if response.status_code == 403:
                st.warning("⚠️ OAuth 403: Check redirect URI and credentials in Google Cloud Console")
            return None
        
        token_info = response.json()
        access_token = token_info.get("access_token")
        
        # Get user info
        user_info_url = "https://www.googleapis.com/oauth2/v2/userinfo"
        headers = {"Authorization": f"Bearer {access_token}"}
        user_response = requests.get(user_info_url, headers=headers)
        
        if user_response.status_code == 200:
            user_data = user_response.json()
            return {
                "email": user_data.get("email"),
                "name": user_data.get("name", user_data.get("email")),
                "provider": "google"
            }
    except Exception as e:
        st.error(f"Google authentication error: {e}")
    
    return None

def authenticate_github(code: str, redirect_uri: str) -> Optional[dict]:
    """Authenticate with GitHub OAuth."""
    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:
        return None
    
    # Exchange code for token
    token_url = "https://github.com/login/oauth/access_token"
    token_data = {
        "client_id": GITHUB_CLIENT_ID,
        "client_secret": GITHUB_CLIENT_SECRET,
        "code": code,
        "redirect_uri": redirect_uri
    }
    headers = {"Accept": "application/json"}
    
    try:
        response = requests.post(token_url, data=token_data, headers=headers, timeout=10)
        if response.status_code != 200:
            # Log error for debugging
            if response.status_code == 403:
                st.warning("⚠️ OAuth 403: Check redirect URI and credentials in GitHub settings")
            return None
        
        token_info = response.json()
        access_token = token_info.get("access_token")
        
        if not access_token:
            return None
        
        # Get user info
        user_info_url = "https://api.github.com/user"
        headers = {"Authorization": f"token {access_token}"}
        user_response = requests.get(user_info_url, headers=headers)
        
        if user_response.status_code == 200:
            user_data = user_response.json()
            email = user_data.get("email")
            if not email:
                # GitHub may not return email, try email endpoint
                email_response = requests.get("https://api.github.com/user/emails", headers=headers)
                if email_response.status_code == 200:
                    emails = email_response.json()
                    email = emails[0].get("email") if emails else None
            
            return {
                "email": email or f"{user_data.get('login')}@github.local",
                "name": user_data.get("name", user_data.get("login")),
                "provider": "github"
            }
    except Exception as e:
        st.error(f"GitHub authentication error: {e}")
    
    return None

def get_google_auth_url(redirect_uri: str) -> str:
    """Generate Google OAuth URL."""
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online"
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

def get_github_auth_url(redirect_uri: str) -> str:
    """Generate GitHub OAuth URL."""
    params = {
        "client_id": GITHUB_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "scope": "user:email"
    }
    return f"https://github.com/login/oauth/authorize?{urlencode(params)}"

def check_authentication() -> bool:
    """Check if user is authenticated."""
    if "auth_token" not in st.session_state:
        return False
    
    session = get_session(st.session_state.auth_token)
    if session:
        st.session_state.user_id = session["user_id"]
        st.session_state.user_role = session["role"]
        return True
    
    # Session expired or invalid
    if "auth_token" in st.session_state:
        del st.session_state.auth_token
    return False

def require_auth():
    """Require authentication, redirect to login if not authenticated."""
    if not check_authentication():
        st.error("🔒 Please log in to access this page.")
        st.stop()

def require_role(required_role: str):
    """Require specific role, show error if not authorized."""
    require_auth()
    if st.session_state.get("user_role") != required_role:
        st.error(f"🚫 Access denied. This page requires {required_role} role.")
        st.stop()

def get_current_user() -> Optional[dict]:
    """Get current authenticated user info."""
    if not check_authentication():
        return None
    
    users_data = get_users()
    user_id = st.session_state.get("user_id")
    if user_id and user_id in users_data["users"]:
        return {"id": user_id, **users_data["users"][user_id]}
    return None

def logout():
    """Logout current user."""
    if "auth_token" in st.session_state:
        delete_session(st.session_state.auth_token)
        del st.session_state.auth_token
    if "user_id" in st.session_state:
        del st.session_state.user_id
    if "user_role" in st.session_state:
        del st.session_state.user_role

