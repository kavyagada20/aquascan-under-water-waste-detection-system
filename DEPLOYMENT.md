# 🚀 Deployment Guide for AquaScan

## Quick Deployment Options

### Option 1: Streamlit Cloud (Easiest - Recommended)

**Steps:**

1. **Push to GitHub**
   ```bash
   # If you haven't created a GitHub repo yet:
   # 1. Go to github.com and create a new repository
   # 2. Copy the repository URL
   
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   git branch -M main
   git push -u origin main
   ```

2. **Deploy on Streamlit Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Sign in with your GitHub account
   - Click **"New app"**
   - Select your repository
   - Set **Main file path**: `app.py`
   - Click **"Deploy"**

3. **Configure Secrets (Optional)**
   - In Streamlit Cloud dashboard, go to **Settings** → **Secrets**
   - Add your OAuth credentials, SMTP settings, etc.
   - Format:
     ```toml
     GOOGLE_CLIENT_ID = "your-id"
     GOOGLE_CLIENT_SECRET = "your-secret"
     # ... etc
     ```

4. **Access Your App**
   - Your app will be live at: `https://your-app-name.streamlit.app`

**Note:** Model file (`best.pt`) is large. Options:
- Upload to GitHub (if < 100MB)
- Use Git LFS for large files
- Store in cloud storage and download on first run

---

### Option 2: Heroku

1. **Install Heroku CLI**
   - Download from [heroku.com](https://devcenter.heroku.com/articles/heroku-cli)

2. **Login and Create App**
   ```bash
   heroku login
   heroku create aquascan-app
   ```

3. **Add Buildpack**
   ```bash
   heroku buildpacks:add heroku/python
   ```

4. **Set Config Vars (Secrets)**
   ```bash
   heroku config:set GOOGLE_CLIENT_ID="your-id"
   heroku config:set GOOGLE_CLIENT_SECRET="your-secret"
   # ... etc
   ```

5. **Deploy**
   ```bash
   git push heroku main
   ```

---

### Option 3: Docker

1. **Create Dockerfile**
   ```dockerfile
   FROM python:3.9-slim
   
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   
   COPY . .
   
   EXPOSE 8501
   CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
   ```

2. **Build and Run**
   ```bash
   docker build -t aquascan .
   docker run -p 8501:8501 aquascan
   ```

---

### Option 4: AWS/GCP/Azure

**AWS (EC2/ECS):**
- Use Docker container
- Deploy to ECS or EC2 instance
- Use S3 for model storage

**Google Cloud Platform:**
- Use Cloud Run (containerized)
- Or App Engine (Python runtime)

**Azure:**
- Use Azure Container Instances
- Or App Service

---

## Important Notes

### Model File Size
- The `best.pt` file is large (usually 50-200MB)
- **GitHub**: Use Git LFS or store elsewhere
- **Streamlit Cloud**: Upload to cloud storage, download on startup
- **Heroku**: Use external storage (S3, etc.)

### Environment Variables
All sensitive data should be in:
- `.streamlit/secrets.toml` (local)
- Platform secrets/config vars (deployed)

### Database Files
- `users.json`, `sessions.json`, `bmc_notifications.csv` are created at runtime
- Consider using a real database (PostgreSQL, MongoDB) for production

---

## Post-Deployment Checklist

- [ ] Test authentication (Demo login works)
- [ ] Test image upload and detection
- [ ] Verify notifications are saved
- [ ] Check admin dashboard access
- [ ] Configure email/API if needed
- [ ] Set up domain (optional)
- [ ] Enable HTTPS (automatic on Streamlit Cloud)

---

## Troubleshooting

### App won't start
- Check logs in deployment platform
- Verify all dependencies in `requirements.txt`
- Ensure model file is accessible

### Model not found
- Check file path in code
- Verify model file is in repository or accessible
- Consider downloading model on first run

### OAuth not working
- Verify redirect URI matches deployment URL
- Check secrets are properly configured
- Use Demo Login as fallback

---

## Support

For deployment issues, check:
- Streamlit Cloud docs: https://docs.streamlit.io/streamlit-cloud
- Heroku docs: https://devcenter.heroku.com
- Your platform's documentation

