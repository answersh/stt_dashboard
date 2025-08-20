#!/bin/bash

# 5. ssh에서 실행을 해야 하고 설치할 패키지와 .sh파일을 만들어줘

# Install required packages
echo "Installing required packages..."
pip install streamlit pandas plotly openpyxl psycopg2-binary

# Run the streamlit app
echo "Starting Streamlit dashboard..."
streamlit run dashboard.py --server.port 8501
