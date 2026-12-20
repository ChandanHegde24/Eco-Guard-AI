import os
from datetime import date, timedelta

import streamlit as st
import folium
from streamlit_folium import st_folium
import requests # To communicate with your FastAPI backend

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
RECENT_ANALYSES_URL = f"{API_BASE_URL}/api/v1/analysis/recent?limit=5"
BACKEND_URL = f"{API_BASE_URL}/api/v1/analyze-region"


def fetch_recent_analyses():
    try:
        response = requests.get(RECENT_ANALYSES_URL, timeout=15)
        if response.status_code == 200:
            return response.json()
    except Exception:
        return []
    return []


def fetch_backend_health():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False

# --- Page Configuration ---
st.set_page_config(page_title="Eco-Guard AI Dashboard", layout="wide")
st.title("🌍 Eco-Guard AI: Environmental Monitoring")
st.markdown("Continuous, AI-powered multi-temporal satellite analysis.")

# --- Sidebar Controls ---
st.sidebar.header("Monitoring Parameters")
target_lat = st.sidebar.number_input("Latitude", value=14.5)
target_lon = st.sidebar.number_input("Longitude", value=75.5)
today = date.today()
date_t1 = st.sidebar.date_input("Time T1 (Baseline)", value=today - timedelta(days=395))
date_t2 = st.sidebar.date_input("Time T2 (Current)", value=today - timedelta(days=30))

st.sidebar.markdown("---")
st.sidebar.markdown("**Project Lead:** Chandan Hegde")
backend_online = fetch_backend_health()
st.sidebar.markdown(
    "**System Status:** 🟢 Online"
    if backend_online
    else "**System Status:** 🔴 Backend unavailable"
)

# --- Main Dashboard Layout ---
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Interactive Map View & Risk Heatmap")
    # Initialize a Folium map centered on the target coordinates
    m = folium.Map(location=[target_lat, target_lon], zoom_start=12)
    
    # In a fully integrated app, you would overlay your GeoPandas risk heatmap here
    recent_runs = fetch_recent_analyses()
    map_risk = recent_runs[0].get("risk_level") if recent_runs else "N/A"
    marker_color = {"Red": "red", "Yellow": "orange", "Green": "green"}.get(map_risk, "blue")
    folium.Circle(
        radius=5000,
        location=[target_lat, target_lon],
        color=marker_color,
        fill=True,
        fill_color=marker_color,
        fill_opacity=0.35,
        tooltip=f"Latest known risk: {map_risk}",
    ).add_to(m)
    
    # Render the map in Streamlit
    st_folium(m, width=700, height=500)

with col2:
    st.subheader("Region-wise Sustainability Score")
    recent_runs = fetch_recent_analyses()

    if recent_runs:
        latest = recent_runs[0]
        health_index = max(0, 100 - latest.get("change_percentage", 0))
        st.metric(
            label="Overall Health Index",
            value=f"{health_index:.1f}/100",
            delta=f"-{latest.get('change_percentage', 0):.2f}%",
        )
    else:
        st.metric(label="Overall Health Index", value="N/A", delta="No data")
    
    st.subheader("Alert Timeline")
    if recent_runs:
        for run in recent_runs:
            ts = run.get("created_at", "")[:19].replace("T", " ")
            risk = run.get("risk_level", "N/A")
            pct = run.get("change_percentage", 0)
            coords = f"({run.get('latitude'):.3f}, {run.get('longitude'):.3f})"
            message = f"{ts}: {pct:.2f}% change at {coords}."
            if risk == "Red":
                st.error(f"🔴 {message}")
            elif risk == "Yellow":
                st.warning(f"🟡 {message}")
            else:
                st.success(f"🟢 {message}")
    else:
        st.info("No recent analysis runs available yet.")

st.markdown("---")

# --- Before/After Comparison ---
st.subheader("Multi-Temporal Analysis: Before/After Image Comparison")

if "thumb_t1" not in st.session_state:
    st.session_state.thumb_t1 = "https://via.placeholder.com/600x400.png?text=Satellite+Image+T1"
if "thumb_t2" not in st.session_state:
    st.session_state.thumb_t2 = "https://via.placeholder.com/600x400.png?text=Satellite+Image+T2"

col_img1, col_img2 = st.columns(2)
with col_img1:
    st.image(st.session_state.thumb_t1, caption="Time T1")
with col_img2:
    st.image(st.session_state.thumb_t2, caption="Time T2")

# --- Action Button ---

if st.button("Run AI Change Detection Analysis"):
    st.session_state.pop("imagery_metadata", None)
    with st.spinner("Analyzing multi-temporal satellite data..."):
        payload = {
            "latitude": target_lat,
            "longitude": target_lon,
            "time_t1": str(date_t1),
            "time_t2": str(date_t2),
        }
        try:
            response = requests.post(BACKEND_URL, json=payload, timeout=60)
            if response.status_code == 200:
                result = response.json()
                st.session_state["imagery_metadata"] = result.get("imagery_metadata", {})
                st.success("Analysis Complete! Risk scoring updated.")
                st.subheader("Analysis Results")
                risk = result.get("risk_assessment", {})
                st.metric(
                    label="Change Detected",
                    value=f"{result.get('change_percentage', 0):.2f}%",
                )
                st.metric(
                    label="Risk Level",
                    value=f"{risk.get('indicator', '')} {risk.get('risk_level', 'N/A')}",
                )
                st.info(f"Recommended Action: **{risk.get('action', 'N/A')}**")

                index_changes = result.get("index_changes", {})
                if index_changes:
                    col_ndvi, col_ndwi = st.columns(2)
                    with col_ndvi:
                        st.metric(
                            label="NDVI Change",
                            value=f"{index_changes.get('ndvi_change_percentage', 0):.2f}%",
                        )
                    with col_ndwi:
                        st.metric(
                            label="NDWI Change",
                            value=f"{index_changes.get('ndwi_change_percentage', 0):.2f}%",
                        )
                
                # Render Real Thumbnails if available
                thumbnails = result.get("thumbnails", {})
                if thumbnails.get("t1") and thumbnails.get("t2"):
                    st.session_state.thumb_t1 = thumbnails["t1"]
                    st.session_state.thumb_t2 = thumbnails["t2"]
                    st.rerun() # Refresh app to update images immediately
            elif response.status_code == 503:
                detail = "Satellite analysis is currently unavailable."
                try:
                    detail = response.json().get("detail", detail)
                except ValueError:
                    pass

                st.warning(detail)
                st.info(
                    "Authenticate Earth Engine by running 'earthengine authenticate' on the backend host, then restart the backend service."
                )
            else:
                st.error(f"Backend returned error {response.status_code}: {response.text}")
        except requests.exceptions.ConnectionError:
            st.error("Could not connect to the backend. Make sure the FastAPI server is running on http://localhost:8000")
        except Exception as e:
            st.error(f"An error occurred: {e}")

imagery_metadata = st.session_state.get("imagery_metadata", {})
if imagery_metadata:
    st.subheader("Satellite imagery windows used")
    for period, details in imagery_metadata.items():
        st.caption(
            f"{period.upper()}: {details['start']} through {details['end_exclusive']} "
            f"(up to {details['window_days']} days; cloud-cover limit "
            f"{details['cloud_cover_limit_percent']}%; "
            f"{details['image_count']} scenes)"
        )
    if any(
        details["window_days"] > 30 or details["cloud_cover_limit_percent"] > 20
        for details in imagery_metadata.values()
    ):
        st.warning(
            "The requested dates did not have enough clear scenes, so a wider "
            "time window or higher scene cloud limit was used. Review these "
            "periods when interpreting the comparison."
        )
