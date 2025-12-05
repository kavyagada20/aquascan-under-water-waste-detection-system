"""
Notification System for BMC Alerts
Supports email notifications and API integration
"""

import streamlit as st
import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from datetime import datetime
import pandas as pd
import requests
from typing import Optional, Dict, List

ROOT = Path(__file__).resolve().parent
NOTIFICATION_LOG = ROOT / "bmc_notifications.csv"

# Try to get secrets, fallback to defaults
try:
    _secrets = st.secrets
    SMTP_SERVER = _secrets.get("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = _secrets.get("SMTP_PORT", 587)
    SMTP_USER = _secrets.get("SMTP_USER", "")
    SMTP_PASSWORD = _secrets.get("SMTP_PASSWORD", "")
    BMC_EMAIL = _secrets.get("BMC_EMAIL", "pollution@bmc.gov.in")
    BMC_API_URL = _secrets.get("BMC_API_URL", "")
    BMC_API_KEY = _secrets.get("BMC_API_KEY", "")
except (FileNotFoundError, AttributeError, KeyError):
    # Secrets file doesn't exist or key not found - use defaults
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587
    SMTP_USER = ""
    SMTP_PASSWORD = ""
    BMC_EMAIL = "pollution@bmc.gov.in"
    BMC_API_URL = ""
    BMC_API_KEY = ""

def send_email_notification(
    to_email: str,
    subject: str,
    body: str,
    image_path: Optional[str] = None
) -> bool:
    """Send email notification."""
    if not SMTP_USER or not SMTP_PASSWORD:
        st.warning("⚠️ Email not configured. Please set SMTP credentials in secrets.")
        return False
    
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'html'))
        
        # Attach image if provided
        if image_path and Path(image_path).exists():
            with open(image_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {Path(image_path).name}'
                )
                msg.attach(part)
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        st.error(f"❌ Email sending failed: {str(e)}")
        return False

def send_api_notification(notification_data: Dict) -> bool:
    """Send notification via API/webhook."""
    if not BMC_API_URL:
        return False
    
    try:
        headers = {}
        if BMC_API_KEY:
            headers["Authorization"] = f"Bearer {BMC_API_KEY}"
        
        response = requests.post(
            BMC_API_URL,
            json=notification_data,
            headers=headers,
            timeout=10
        )
        return response.status_code in [200, 201]
    except Exception as e:
        st.warning(f"⚠️ API notification failed: {str(e)}")
        return False

def create_notification_body(
    location: str,
    waste_count: int,
    waste_types: List[str],
    timestamp: str,
    reporter_name: Optional[str] = None
) -> str:
    """Create HTML email body for notification."""
    waste_list = ", ".join(waste_types) if waste_types else "Unknown"
    
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #667eea;">🌊 AquaScan Pollution Alert</h2>
            
            <div style="background-color: #f0f2f6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <h3 style="margin-top: 0; color: #ff0000;">⚠️ Waste Detected in Water Body</h3>
                
                <p><strong>Location:</strong> {location}</p>
                <p><strong>Timestamp:</strong> {timestamp}</p>
                <p><strong>Waste Items Found:</strong> {waste_count}</p>
                <p><strong>Waste Types:</strong> {waste_list}</p>
                {f'<p><strong>Reported By:</strong> {reporter_name}</p>' if reporter_name else ''}
            </div>
            
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Action Required:</strong></p>
                <ul>
                    <li>Dispatch cleanup team to the location</li>
                    <li>Verify the pollution report</li>
                    <li>Take appropriate environmental action</li>
                </ul>
            </div>
            
            <p style="color: #666; font-size: 12px; margin-top: 30px;">
                This is an automated notification from AquaScan Water Pollution Detection System.
            </p>
        </div>
    </body>
    </html>
    """
    return html_body

def send_bmc_notification(
    location: str,
    waste_count: int,
    waste_types: List[str],
    image_path: Optional[str] = None,
    reporter_name: Optional[str] = None
) -> Dict:
    """Send comprehensive notification to BMC via multiple channels."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    notification = {
        'timestamp': timestamp,
        'location': location,
        'waste_count': waste_count,
        'waste_types': waste_types,
        'image': image_path or 'camera_capture',
        'reporter': reporter_name,
        'status': 'Pending',
        'email_sent': False,
        'api_sent': False
    }
    
    # Send email notification
    subject = f"🌊 AquaScan Alert: {waste_count} Waste Item(s) Detected at {location}"
    body = create_notification_body(
        location, waste_count, waste_types, timestamp, reporter_name
    )
    
    notification['email_sent'] = send_email_notification(
        BMC_EMAIL,
        subject,
        body,
        image_path
    )
    
    # Send API notification
    notification['api_sent'] = send_api_notification(notification)
    
    # Update status
    if notification['email_sent'] or notification['api_sent']:
        notification['status'] = 'Sent to BMC'
    else:
        notification['status'] = 'Queued for BMC'
    
    # Log to CSV
    try:
        df = pd.DataFrame([notification])
        header = not NOTIFICATION_LOG.exists()
        df.to_csv(NOTIFICATION_LOG, mode='a', header=header, index=False)
    except Exception as exc:
        st.warning(f"⚠️ Unable to write notification log: {exc}")
    
    return notification

def get_notification_history(limit: int = 50) -> pd.DataFrame:
    """Get notification history from CSV."""
    if not NOTIFICATION_LOG.exists():
        return pd.DataFrame()
    
    try:
        df = pd.read_csv(NOTIFICATION_LOG)
        return df.tail(limit)
    except:
        return pd.DataFrame()

