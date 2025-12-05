#!/bin/bash
mkdir -p .streamlit

cat > .streamlit/config.toml << EOF
[server]
port = 8501
enableCORS = false
enableXsrfProtection = false
EOF

echo "Streamlit configuration created!"

