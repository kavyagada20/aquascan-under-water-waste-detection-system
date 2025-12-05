# 🌊 AquaScan - Water Pollution Detection System

AquaScan is an AI-powered web application for detecting plastic waste and pollution in water bodies. It uses YOLO (You Only Look Once) deep learning models to identify various types of waste in images and automatically notify authorities.

## ✨ Features

- 📸 **Image Upload**: Upload images of water bodies for analysis
- 📷 **Camera Capture**: Real-time capture and detection
- 🤖 **AI Detection**: Advanced YOLO model detects 15+ waste types
- 📢 **BMC Notification**: Automatic alerts to municipal authorities
- 🔐 **Authentication**: Google/GitHub OAuth + Demo login
- 👑 **Role-Based Access**: Admin (BMC) and User (Citizen) roles
- 📊 **Admin Dashboard**: View all notifications and manage users
- 📍 **Location Tracking**: Geotag pollution reports

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- pip or conda

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd AquaScan-review
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure secrets (optional)**
   ```bash
   mkdir -p .streamlit
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   # Edit .streamlit/secrets.toml with your credentials
   ```

4. **Run the application**
   ```bash
   streamlit run app.py
   ```

5. **Access the app**
   - Open your browser to `http://localhost:8501`
   - Use Demo Login (no setup required)

## 📋 Model Classes

The YOLO model can detect:
- Mask, Can, Cellphone, Electronics, Glass Bottle (gbottle)
- Glove, Metal, Misc, Net, Plastic Bag (pbag)
- Plastic Bottle (pbottle), Plastic, Rod, Sunglasses, Tire

## 🔐 Authentication

### Demo Login (Recommended for Testing)
- No configuration needed
- Enter any email (e.g., `admin@bmc.gov.in` for admin access)
- Works immediately

### OAuth Setup (Optional)
See `OAUTH_SETUP.md` for Google/GitHub OAuth configuration.

## 📢 Notifications

Notifications are saved to:
- **CSV File**: `bmc_notifications.csv` (always saved)
- **Email**: Sent to `pollution@bmc.gov.in` (if SMTP configured)
- **API**: Webhook to BMC system (if API configured)

## 🌐 Deployment

### Streamlit Cloud (Recommended)

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy on Streamlit Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Sign in with GitHub
   - Click "New app"
   - Select your repository
   - Set main file: `app.py`
   - Add secrets in the dashboard (if using OAuth/Email)

3. **Configure Secrets in Streamlit Cloud**
   - Go to app settings → Secrets
   - Add your OAuth credentials, SMTP settings, etc.

### Other Deployment Options

- **Heroku**: Use Procfile and requirements.txt
- **Docker**: Build container with Dockerfile
- **AWS/GCP/Azure**: Deploy as containerized service

## 📁 Project Structure

```
AquaScan-review/
├── app.py                 # Main Streamlit application
├── auth.py                # Authentication module
├── notifications.py       # BMC notification system
├── requirements.txt        # Python dependencies
├── .streamlit/
│   ├── secrets.toml       # Configuration (not in git)
│   └── secrets.toml.example
├── results/
│   └── best.pt            # YOLO model weights
├── README.md
├── README_AUTH.md         # Authentication setup guide
└── OAUTH_SETUP.md         # OAuth configuration guide
```

## 🛠️ Configuration

### Environment Variables / Secrets

Create `.streamlit/secrets.toml`:

```toml
# OAuth (Optional)
GOOGLE_CLIENT_ID = ""
GOOGLE_CLIENT_SECRET = ""
GITHUB_CLIENT_ID = ""
GITHUB_CLIENT_SECRET = ""

# Email (Optional)
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "your-email@gmail.com"
SMTP_PASSWORD = "your-app-password"
BMC_EMAIL = "pollution@bmc.gov.in"

# API (Optional)
BMC_API_URL = ""
BMC_API_KEY = ""
```

## 👥 User Roles

- **User (Citizen)**: Upload images, detect waste, notify BMC
- **Admin (BMC)**: All user features + view all notifications, manage users

Default admin: `admin@bmc.gov.in` (created automatically)

## 📊 Admin Features

- View all pollution notifications
- Statistics and metrics
- User management
- Access via sidebar → "View All Notifications"

## 🔧 Troubleshooting

### Model not found
- Ensure `results/best.pt` exists
- Or place model file in project root

### OAuth errors
- Use Demo Login instead
- Or configure OAuth properly (see `OAUTH_SETUP.md`)

### Detection issues
- Lower confidence threshold (try 0.15 or 0.10)
- Check "View All Detections" expandable section

## 📝 License

This project is for educational/environmental purposes.

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a pull request.

## 📧 Contact

For issues or questions, please open a GitHub issue.

---

**Made for cleaner water, healthier communities** 🌊

