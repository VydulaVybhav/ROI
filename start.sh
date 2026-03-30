#!/bin/bash

set -e

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/Scripts/activate 2>/dev/null || source venv/bin/activate
else
    echo "No venv found. Creating one..."
    python -m venv venv
    source venv/Scripts/activate 2>/dev/null || source venv/bin/activate
    pip install -r requirements.txt
fi

# Check for .env
if [ ! -f ".env" ]; then
    echo "Warning: .env file not found. Make sure SUPABASE_URL and SUPABASE_KEY are set."
fi

# Launch app
streamlit run app.py
