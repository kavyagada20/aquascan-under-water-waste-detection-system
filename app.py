#!/usr/bin/env python3
"""
🌊 AquaScan - Water Pollution Detection Web App
- Upload images or capture from camera
- Real-time waste detection
- Notify BMC of pollution
- Location tracking
- Authentication and role-based access control
"""

import streamlit as st
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import datetime
from ultralytics import YOLO
import pandas as pd
import os
from urllib.parse import parse_qs, urlparse

# Import authentication and notifications
import auth
import notifications

# Page configuration
st.set_page_config(
    page_title="🌊 AquaScan - Water Pollution Detector",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .detection-box {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 4px solid #667eea;
    }
    .waste-alert {
        background-color: #ffcccc;
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #ff0000;
    }
    .clean-alert {
        background-color: #ccffcc;
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #00cc00;
    }
    .login-box {
        max-width: 400px;
        margin: 50px auto;
        padding: 30px;
        border: 2px solid #667eea;
        border-radius: 10px;
        background-color: #f9f9f9;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'detection_results' not in st.session_state:
    st.session_state.detection_results = None
if 'uploaded_image' not in st.session_state:
    st.session_state.uploaded_image = None

# Paths
ROOT = Path(__file__).resolve().parent
print(f"DEBUG: ROOT = {ROOT}")

# Try multiple possible locations for the model
possible_paths = [
    ROOT / "results" / "best.pt",
    ROOT / "runs" / "detect" / "train" / "weights" / "best.pt",
    ROOT / "best.pt",
]

WEIGHTS_PATH = None
for path in possible_paths:
    print(f"DEBUG: Checking {path}")
    if path.exists():
        WEIGHTS_PATH = path
        print(f"DEBUG: Found model at {path}")
        break

if WEIGHTS_PATH is None:
    # List all .pt files in the directory
    pt_files = list(ROOT.rglob("*.pt"))
    print(f"DEBUG: Available .pt files: {pt_files}")
    if pt_files:
        WEIGHTS_PATH = pt_files[0]
        print(f"DEBUG: Using first .pt file: {WEIGHTS_PATH}")

@st.cache_resource
def load_model():
    """Load YOLO model."""
    if WEIGHTS_PATH is None:
        st.error(f"❌ Model not found!")
        st.error(f"Searched in:\n{chr(10).join([str(p) for p in possible_paths])}")
        st.info(f"Root directory: {ROOT}")
        
        # List .pt files
        pt_files = list(ROOT.rglob("*.pt"))
        if pt_files:
            st.info(f"Found .pt files:\n{chr(10).join([str(p) for p in pt_files])}")
        else:
            st.warning("No .pt files found in project directory!")
        return None
    
    try:
        st.info(f"✅ Loading model from: {WEIGHTS_PATH}")
        model = YOLO(str(WEIGHTS_PATH))
        st.success(f"✅ Model loaded successfully!")
        return model
    except Exception as e:
        st.error(f"❌ Error loading model: {str(e)}")
        return None

def detect_waste(image, model, confidence_threshold=0.25):
    """Detect waste in image with adjustable confidence threshold."""
    if image is None or model is None:
        return None, []
    
    try:
        # Clamp threshold to a sane range for YOLO
        confidence_threshold = float(np.clip(confidence_threshold, 0.01, 0.99))
        
        # Convert PIL to numpy
        if isinstance(image, Image.Image):
            img_array = np.array(image.convert("RGB"))
        else:
            img_array = image
        
        # Run inference
        results = model.predict(
            source=img_array,
            conf=confidence_threshold,
            imgsz=640,
            verbose=False
        )
        
        result = results[0] if isinstance(results, (list, tuple)) else results
        
        detections = []
        if hasattr(result, 'boxes') and result.boxes is not None:
            boxes = result.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                confidence = float(box.conf[0])
                if confidence < confidence_threshold:
                    continue
                class_id = int(box.cls[0])
                class_name = model.names[class_id]
                
                detections.append({
                    'class': class_name,
                    'confidence': confidence,
                    'bbox': (x1, y1, x2, y2)
                })
        
        return result, detections
    except Exception as e:
        st.error(f"❌ Detection error: {str(e)}")
        return None, []

def draw_detections(image, detections, model):
    """Draw bounding boxes on image."""
    if isinstance(image, Image.Image):
        img_array = np.array(image)
    else:
        img_array = image.copy()
    
    img_rgb = img_array.copy()
    
    colors = [
        (0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255), (0, 255, 255)
    ]
    
    for idx, det in enumerate(detections):
        x1, y1, x2, y2 = det['bbox']
        color = colors[idx % len(colors)]
        thickness = 2
        
        cv2.rectangle(img_rgb, (x1, y1), (x2, y2), color, thickness)
        
        label = f"{det['class']}: {det['confidence']:.2%}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.6
        
        cv2.putText(img_rgb, label, (x1, y1 - 10), font, font_scale, color, 2)
    
    return Image.fromarray(img_rgb)

def show_login_page():
    """Display login page with OAuth options."""
    st.markdown("<div class='login-box'>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align: center; color: #667eea;'>🌊 AquaScan Login</h2>", unsafe_allow_html=True)
    
    # Check for OAuth callback
    query_params = st.query_params
    code = query_params.get("code")
    if isinstance(code, list):
        code = code[0] if code else None
    provider = query_params.get("provider")
    if isinstance(provider, list):
        provider = provider[0] if provider else None
    
    if code and provider:
        # Handle OAuth callback
        # Use the same redirect URI that was used for the auth request
        redirect_uri = "http://localhost:8501/"
        
        user_data = None
        
        try:
            if provider == "google":
                if not auth.GOOGLE_CLIENT_ID:
                    st.error("❌ Google OAuth not configured. Please use Demo Login.")
                else:
                    user_data = auth.authenticate_google(code, redirect_uri)
            elif provider == "github":
                if not auth.GITHUB_CLIENT_ID:
                    st.error("❌ GitHub OAuth not configured. Please use Demo Login.")
                else:
                    user_data = auth.authenticate_github(code, redirect_uri)
            
            if user_data:
                # Create or get user
                user = auth.get_user_by_email(user_data["email"])
                if not user:
                    user_id = auth.create_user(
                        user_data["email"],
                        user_data["name"],
                        role=auth.ROLE_USER,
                        provider=user_data["provider"]
                    )
                else:
                    user_id = user["id"]
                
                # Create session
                user_info = auth.get_users()["users"][user_id]
                token = auth.create_session(user_id, user_info["role"])
                st.session_state.auth_token = token
                st.rerun()
            else:
                st.error("❌ Authentication failed. Please try Demo Login instead.")
        except Exception as e:
            st.error(f"❌ OAuth error: {str(e)}")
            st.info("💡 OAuth is not configured. Please use Demo Login - it works without any setup!")
    
    # Login options
    col1, col2 = st.columns(2)
    
    with col1:
        if not auth.GOOGLE_CLIENT_ID:
            st.button("🔵 Login with Google", use_container_width=True, disabled=True)
            st.caption("⚠️ Not configured")
        else:
            if st.button("🔵 Login with Google", use_container_width=True):
                # Get current URL for redirect URI
                try:
                    import socket
                    hostname = socket.gethostname()
                    redirect_uri = f"http://localhost:8501/"
                except:
                    redirect_uri = "http://localhost:8501/"
                
                try:
                    auth_url = auth.get_google_auth_url(redirect_uri)
                    st.markdown(f'<meta http-equiv="refresh" content="0; url={auth_url}">', unsafe_allow_html=True)
                    st.link_button("Continue to Google", auth_url)
                except Exception as e:
                    st.error(f"❌ OAuth error: {str(e)}")
                    st.info("💡 Use Demo Login instead - no configuration needed!")
    
    with col2:
        if not auth.GITHUB_CLIENT_ID:
            st.button("⚫ Login with GitHub", use_container_width=True, disabled=True)
            st.caption("⚠️ Not configured")
        else:
            if st.button("⚫ Login with GitHub", use_container_width=True):
                # Get current URL for redirect URI
                try:
                    import socket
                    hostname = socket.gethostname()
                    redirect_uri = f"http://localhost:8501/"
                except:
                    redirect_uri = "http://localhost:8501/"
                
                try:
                    auth_url = auth.get_github_auth_url(redirect_uri)
                    st.markdown(f'<meta http-equiv="refresh" content="0; url={auth_url}">', unsafe_allow_html=True)
                    st.link_button("Continue to GitHub", auth_url)
                except Exception as e:
                    st.error(f"❌ OAuth error: {str(e)}")
                    st.info("💡 Use Demo Login instead - no configuration needed!")
    
    st.markdown("---")
    st.markdown("<p style='text-align: center;'>Or use demo credentials:</p>", unsafe_allow_html=True)
    
    # Demo login (for testing without OAuth)
    with st.form("demo_login"):
        email = st.text_input("Email", placeholder="user@example.com")
        password = st.text_input("Password", type="password", placeholder="demo123")
        submitted = st.form_submit_button("🔓 Demo Login", use_container_width=True)
        
        if submitted:
            # Simple demo authentication (create user if doesn't exist)
            user = auth.get_user_by_email(email)
            if not user:
                # Create demo user
                user_id = auth.create_user(email, email.split("@")[0], role=auth.ROLE_USER)
                user_info = auth.get_users()["users"][user_id]
            else:
                user_id = user["id"]
                user_info = user
            
            # Create session (no password check for demo)
            token = auth.create_session(user_id, user_info["role"])
            st.session_state.auth_token = token
            st.success("✅ Logged in successfully!")
            st.rerun()
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Admin demo account info
    with st.expander("ℹ️ Demo Accounts"):
        st.write("""
        **User Account (Citizen):**
        - Email: citizen@aquascan.local
        - Role: User
        - Can: Upload images, detect waste, notify BMC
        
        **Admin Account (BMC):**
        - Email: admin@bmc.gov.in
        - Role: Admin
        - Can: All user features + view all notifications, manage users
        """)

# Main app logic
def main_app():
    """Main application after authentication."""
    # Check authentication
    if not auth.check_authentication():
        show_login_page()
        return
    
    # Get current user
    current_user = auth.get_current_user()
    user_role = st.session_state.get("user_role", auth.ROLE_USER)
    
    # Header with user info
    user_name = current_user.get("name", "User") if current_user else "User"
    role_badge = "👑 Admin" if user_role == auth.ROLE_ADMIN else "👤 Citizen"
    
    st.markdown(f"""
    <div class='header'>
        <h1>🌊 AquaScan</h1>
        <p>Water Pollution Detection System</p>
        <p style='font-size: 14px; margin-top: 10px;'>
            Welcome, {user_name} | {role_badge}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.title("⚙️ Configuration")
        
        # Logout button
        if st.button("🚪 Logout", use_container_width=True):
            auth.logout()
            st.rerun()
        
        st.markdown("---")
        
        location = st.text_input(
            "📍 Location",
            value="Vile Parle West, Mumbai",
            help="Enter the location of the water body"
        )
        
        confidence_threshold = st.slider(
            "🎯 Confidence Threshold",
            0.0, 1.0, 0.25,
            help="Minimum confidence score for detection"
        )
        st.caption("Detections must exceed this probability before they are accepted.")
        
        st.markdown("---")
        
        # Admin section
        if user_role == auth.ROLE_ADMIN:
            st.title("👑 Admin Panel")
            if st.button("📊 View All Notifications", use_container_width=True):
                st.session_state.show_admin_dashboard = True
        
        st.markdown("---")
        
        # Notification info
        notification_path = notifications.NOTIFICATION_LOG
        if notification_path.exists():
            try:
                df = pd.read_csv(notification_path)
                notification_count = len(df)
                st.metric("📢 Total Notifications", notification_count)
                if notification_count > 0:
                    st.caption(f"Saved to: `{notification_path.name}`")
            except:
                pass
        
        st.markdown("---")
        st.title("📊 About AquaScan")
        st.info("""
        AquaScan uses AI to detect plastic waste and pollution in water bodies.
        
        **Features:**
        - 📸 Image Upload
        - 📷 Camera Capture
        - 🤖 AI Detection
        - 📢 BMC Notification
        - 📍 Location Tracking
        
        **Notifications:**
        - Saved to: `bmc_notifications.csv`
        - Can be emailed (if configured)
        - Viewable in Admin Dashboard
        """)
    
    # Main content
    if user_role == auth.ROLE_ADMIN and st.session_state.get("show_admin_dashboard", False):
        # Admin Dashboard
        st.header("👑 BMC Admin Dashboard")
        
        tab_admin1, tab_admin2 = st.tabs(["📢 Notifications", "👥 User Management"])
        
        with tab_admin1:
            st.subheader("All Pollution Notifications")
            notifications_df = notifications.get_notification_history(limit=100)
            
            if not notifications_df.empty:
                st.dataframe(notifications_df, use_container_width=True)
                
                # Statistics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Reports", len(notifications_df))
                with col2:
                    st.metric("Pending", len(notifications_df[notifications_df['status'] == 'Pending']))
                with col3:
                    st.metric("Sent", len(notifications_df[notifications_df['status'] == 'Sent to BMC']))
                with col4:
                    st.metric("Total Waste Items", int(notifications_df['waste_count'].sum()) if 'waste_count' in notifications_df.columns else 0)
            else:
                st.info("No notifications yet.")
        
        with tab_admin2:
            st.subheader("User Management")
            users_data = auth.get_users()
            
            if users_data["users"]:
                user_list = []
                for user_id, user_info in users_data["users"].items():
                    user_list.append({
                        "ID": user_id[:8] + "...",
                        "Email": user_info.get("email", "N/A"),
                        "Name": user_info.get("name", "N/A"),
                        "Role": user_info.get("role", "user"),
                        "Provider": user_info.get("provider", "local")
                    })
                
                st.dataframe(pd.DataFrame(user_list), use_container_width=True)
            else:
                st.info("No users registered yet.")
        
        if st.button("← Back to Main App"):
            st.session_state.show_admin_dashboard = False
            st.rerun()
        
        return
    
    # Load model
    st.info("🔄 Loading model...")
    model = load_model()
    
    if model is None:
        st.error("❌ Cannot proceed without model. Please check model file path.")
        st.stop()
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📸 Upload Image", "📷 Camera", "📊 Results", "📋 Report"])
    
    # Tab 1: Upload Image
    with tab1:
        st.header("📸 Upload Water Body Image")
        
        uploaded_file = st.file_uploader(
            "Choose an image (JPG, PNG)",
            type=['jpg', 'jpeg', 'png'],
            help="Upload a clear image of the water body"
        )
        
        if uploaded_file is not None:
            image = Image.open(uploaded_file).convert("RGB")
            st.session_state.uploaded_image = image
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Original Image")
                st.image(image)
            
            with col2:
                st.subheader("Detection Analysis")
                
                if st.button("🔍 Detect Waste", key="detect_upload"):
                    with st.spinner("Analyzing image..."):
                        # Use lower threshold for initial detection to catch more items
                        result, detections = detect_waste(image, model, confidence_threshold)
                        
                        # Also run with lower threshold to show all possible detections
                        result_low, detections_low = detect_waste(image, model, max(0.1, confidence_threshold * 0.5))
                        
                        # Debug: Show all detections (even below threshold)
                        all_detections = []
                        if result and hasattr(result, 'boxes') and result.boxes is not None:
                            boxes = result.boxes
                            for box in boxes:
                                confidence = float(box.conf[0])
                                class_id = int(box.cls[0])
                                class_name = model.names[class_id]
                                all_detections.append({
                                    'class': class_name,
                                    'confidence': confidence
                                })
                        
                        # Show model classes for reference
                        model_classes = list(model.names.values()) if hasattr(model, 'names') else []
                        
                        st.session_state.detection_results = {
                            'image': image,
                            'detections': detections,
                            'all_detections': all_detections,
                            'detections_low': detections_low,
                            'model_classes': model_classes,
                            'location': location,
                            'timestamp': datetime.datetime.now(),
                            'confidence_threshold': confidence_threshold
                        }
                    
                    # Show model classes
                    if model_classes:
                        with st.expander("ℹ️ Model can detect these waste types"):
                            st.write(", ".join(model_classes))
                    
                    # Show detections with lower threshold if more found
                    if len(detections_low) > len(detections):
                        st.info(f"💡 Found {len(detections_low)} items with lower threshold. Current threshold ({confidence_threshold:.2%}) filtered to {len(detections)} items.")
                        with st.expander(f"🔍 View All {len(detections_low)} Detections (Lower Threshold)"):
                            for i, det in enumerate(detections_low, 1):
                                status = "✅" if det['confidence'] >= confidence_threshold else "⚠️"
                                st.write(f"{status} **{i}. {det['class']}** - Confidence: {det['confidence']:.2%}")
                            st.info(f"💡 Lower the confidence threshold slider to {min([d['confidence'] for d in detections_low]):.2%} to see all detections")
                    
                    # Show debug info if no detections but model found something
                    if not detections and all_detections:
                        st.warning(f"⚠️ Model found {len(all_detections)} object(s), but all below confidence threshold ({confidence_threshold:.2%})")
                        with st.expander("🔍 View All Detections (Below Threshold)"):
                            for i, det in enumerate(all_detections, 1):
                                st.write(f"**{i}. {det['class']}** - Confidence: {det['confidence']:.2%}")
                            st.info(f"💡 Try lowering the confidence threshold (currently {confidence_threshold:.2%}) to see these detections")
                    
                    if detections:
                        st.markdown(f"<div class='waste-alert'><h3>⚠️ Waste Detected!</h3><p>Found {len(detections)} waste item(s)</p></div>", unsafe_allow_html=True)
                        
                        # Show detections
                        for i, det in enumerate(detections, 1):
                            st.write(f"**{i}. {det['class']}** - Confidence: {det['confidence']:.2%}")
                        
                        # Draw and display
                        annotated_image = draw_detections(image, detections, model)
                        st.subheader("Annotated Image")
                        st.image(annotated_image)
                        
                        # Notify BMC button
                        if st.button("📢 Notify BMC", key="notify_upload"):
                            reporter_name = current_user.get("name", "Anonymous") if current_user else "Anonymous"
                            notification = notifications.send_bmc_notification(
                                location,
                                len(detections),
                                [d['class'] for d in detections],
                                image_path=uploaded_file.name,
                                reporter_name=reporter_name
                            )
                            
                            if notification.get('email_sent') or notification.get('api_sent'):
                                st.success(f"✅ Notification sent to BMC!")
                            else:
                                st.warning("⚠️ Notification queued (email/API not configured)")
                            
                            # Show where notification is saved
                            notification_path = notifications.NOTIFICATION_LOG
                            st.info(f"📁 Notification saved to: `{notification_path}`")
                            st.json(notification)
                    else:
                        st.markdown("<div class='clean-alert'><h3>✅ Clean Water</h3><p>No waste detected in this image</p></div>", unsafe_allow_html=True)
    
    # Tab 2: Camera
    with tab2:
        st.header("📷 Capture from Camera")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Original Image")
            camera_image = st.camera_input("Take a picture")
            
            if camera_image is not None:
                image = Image.open(camera_image).convert("RGB")
                st.session_state.uploaded_image = image
        
        with col2:
            st.subheader("Detection Analysis")
            
            if camera_image is not None:
                if st.button("🔍 Detect Waste", key="detect_camera"):
                    with st.spinner("Analyzing image..."):
                        image = Image.open(camera_image).convert("RGB")
                        # Use lower threshold for initial detection to catch more items
                        result, detections = detect_waste(image, model, confidence_threshold)
                        
                        # Also run with lower threshold to show all possible detections
                        result_low, detections_low = detect_waste(image, model, max(0.1, confidence_threshold * 0.5))
                        
                        # Debug: Show all detections (even below threshold)
                        all_detections = []
                        if result and hasattr(result, 'boxes') and result.boxes is not None:
                            boxes = result.boxes
                            for box in boxes:
                                confidence = float(box.conf[0])
                                class_id = int(box.cls[0])
                                class_name = model.names[class_id]
                                all_detections.append({
                                    'class': class_name,
                                    'confidence': confidence
                                })
                        
                        # Show model classes for reference
                        model_classes = list(model.names.values()) if hasattr(model, 'names') else []
                        
                        st.session_state.detection_results = {
                            'image': image,
                            'detections': detections,
                            'all_detections': all_detections,
                            'detections_low': detections_low,
                            'model_classes': model_classes,
                            'location': location,
                            'timestamp': datetime.datetime.now(),
                            'confidence_threshold': confidence_threshold
                        }
                    
                    # Show model classes
                    if model_classes:
                        with st.expander("ℹ️ Model can detect these waste types"):
                            st.write(", ".join(model_classes))
                    
                    # Show detections with lower threshold if more found
                    if len(detections_low) > len(detections):
                        st.info(f"💡 Found {len(detections_low)} items with lower threshold. Current threshold ({confidence_threshold:.2%}) filtered to {len(detections)} items.")
                        with st.expander(f"🔍 View All {len(detections_low)} Detections (Lower Threshold)"):
                            for i, det in enumerate(detections_low, 1):
                                status = "✅" if det['confidence'] >= confidence_threshold else "⚠️"
                                st.write(f"{status} **{i}. {det['class']}** - Confidence: {det['confidence']:.2%}")
                            st.info(f"💡 Lower the confidence threshold slider to {min([d['confidence'] for d in detections_low]):.2%} to see all detections")
                    
                    # Show debug info if no detections but model found something
                    if not detections and all_detections:
                        st.warning(f"⚠️ Model found {len(all_detections)} object(s), but all below confidence threshold ({confidence_threshold:.2%})")
                        with st.expander("🔍 View All Detections (Below Threshold)"):
                            for i, det in enumerate(all_detections, 1):
                                st.write(f"**{i}. {det['class']}** - Confidence: {det['confidence']:.2%}")
                            st.info(f"💡 Try lowering the confidence threshold (currently {confidence_threshold:.2%}) to see these detections")
                    
                    if detections:
                        st.markdown(f"<div class='waste-alert'><h3>⚠️ Waste Detected!</h3><p>Found {len(detections)} waste item(s)</p></div>", unsafe_allow_html=True)
                        
                        for i, det in enumerate(detections, 1):
                            st.write(f"**{i}. {det['class']}** - Confidence: {det['confidence']:.2%}")
                        
                        annotated_image = draw_detections(image, detections, model)
                        st.image(annotated_image)
                        
                        if st.button("📢 Notify BMC", key="notify_camera"):
                            reporter_name = current_user.get("name", "Anonymous") if current_user else "Anonymous"
                            notification = notifications.send_bmc_notification(
                                location,
                                len(detections),
                                [d['class'] for d in detections],
                                image_path="camera_capture",
                                reporter_name=reporter_name
                            )
                            
                            if notification.get('email_sent') or notification.get('api_sent'):
                                st.success(f"✅ Notification sent to BMC!")
                            else:
                                st.warning("⚠️ Notification queued (email/API not configured)")
                            
                            # Show where notification is saved
                            notification_path = notifications.NOTIFICATION_LOG
                            st.info(f"📁 Notification saved to: `{notification_path}`")
                            st.json(notification)
                    else:
                        st.markdown("<div class='clean-alert'><h3>✅ Clean Water</h3><p>No waste detected</p></div>", unsafe_allow_html=True)
    
    # Tab 3: Results
    with tab3:
        st.header("📊 Detection Results")
        
        if st.session_state.detection_results:
            results = st.session_state.detection_results
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Image")
                st.image(results['image'])
            
            with col2:
                st.subheader("Statistics")
                st.metric("Total Detections", len(results['detections']))
                st.metric("Location", results['location'])
                st.metric("Timestamp", results['timestamp'].strftime('%Y-%m-%d %H:%M:%S'))
                stored_threshold = results.get('confidence_threshold', confidence_threshold)
                st.metric("Confidence Threshold", f"{stored_threshold:.2f}")
                
                if results['detections']:
                    # Create dataframe
                    df_data = [
                        {
                            'Waste Type': d['class'],
                            'Confidence': f"{d['confidence']:.2%}"
                        }
                        for d in results['detections']
                    ]
                    
                    st.subheader("Detected Objects")
                    st.dataframe(pd.DataFrame(df_data), use_container_width=True)
        else:
            st.info("No detection results yet. Upload or capture an image first!")
    
    # Tab 4: Report
    with tab4:
        st.header("📋 Pollution Report & Notifications")
        
        # Show notification location
        notification_path = notifications.NOTIFICATION_LOG
        st.subheader("📢 Notification Status")
        col1, col2 = st.columns(2)
        
        with col1:
            if notification_path.exists():
                try:
                    df = pd.read_csv(notification_path)
                    st.success(f"✅ {len(df)} notification(s) saved")
                    st.caption(f"Location: `{notification_path}`")
                    if len(df) > 0:
                        st.dataframe(df.tail(5), use_container_width=True)
                except Exception as e:
                    st.error(f"Error reading notifications: {e}")
            else:
                st.info("No notifications yet")
        
        with col2:
            st.info("""
            **Where notifications go:**
            
            1. **CSV File**: `bmc_notifications.csv`
               - Always saved locally
               - Contains all reports
            
            2. **Email** (if configured):
               - Sent to: `pollution@bmc.gov.in`
               - Requires SMTP setup
            
            3. **API** (if configured):
               - Webhook to BMC system
               - Requires API URL/key
            """)
        
        st.markdown("---")
        st.write("""
        ### 🌊 AquaScan Pollution Detection Report
        
        #### Objective
        Monitor and detect plastic waste and pollution in water bodies to facilitate 
        timely environmental action.
        
        #### Current Coverage
        - **Vile Parle West, Mumbai** - Near College
        - More locations to be added
        
        #### Detected Waste Types
        - 🍾 Plastic Bottles
        - 🛍️ Plastic Bags
        - 👕 Plastic Masks
        - 🗑️ Other Plastic Waste
        
        #### How to Report
        1. Upload or capture an image of the water body
        2. Let AquaScan detect waste
        3. Click "Notify BMC" to send an alert
        4. Authorities will be notified of pollution
        
        #### BMC Contact Information
        - 📞 Phone: [To be added]
        - 📧 Email: pollution@bmc.gov.in
        - 🌐 Website: bmc.gov.in
        """)
        
        # Download report
        if st.session_state.detection_results:
            results = st.session_state.detection_results
            
            report_text = f"""
AquaScan - Water Pollution Detection Report
{'=' * 50}

Date: {results['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}
Location: {results['location']}
Reporter: {user_name}

Detections: {len(results['detections'])}

Objects Found:
"""
            
            for i, det in enumerate(results['detections'], 1):
                report_text += f"{i}. {det['class']} - Confidence: {det['confidence']:.2%}\n"
            
            st.download_button(
                label="📥 Download Report",
                data=report_text,
                file_name=f"pollution_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center'>
    <p>🌊 <b>AquaScan</b> - Protecting Our Water Bodies</p>
    <p>Made for cleaner water, healthier communities</p>
    <p><small>© 2024 AquaScan Project | Under Development</small></p>
</div>
""", unsafe_allow_html=True)

# Run main app
if __name__ == "__main__":
    main_app()
