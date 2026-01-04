# app.py
"""
Arcade Handshake V2 - Main Entry Point
"""
import streamlit as st

st.set_page_config(
    page_title="Arcade Handshake V2",
    page_icon="💰",
    layout="wide"
)

# Redirect to dashboard
st.switch_page("pages/1_📊_Dashboard.py")