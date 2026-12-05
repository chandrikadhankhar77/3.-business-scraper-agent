import json
from io import BytesIO
import pandas as pd
import streamlit as st
from agent_pipeline import build_agent_graph
from config import CATEGORY_TAGS, DEFAULT_LOCATION, DEFAULT_RADIUS_KM

st.set_page_config(page_title="Location Business Scraper Agent", page_icon="📍", layout="wide")

if "custom_categories" not in st.session_state:
    st.session_state.custom_categories = dict(CATEGORY_TAGS)
if "scraped_df" not in st.session_state:
    st.session_state.scraped_df = None
if "resolved_loc" not in st.session_state:
    st.session_state.resolved_loc = ""
if "agent_logs" not in st.session_state:
    st.session_state.agent_logs = []

st.title("📍 Location-Based Business Data Scraper Agent")
st.caption("Interactive AI Agent • Live Customization • Direct Table Editing • JSON / CSV / Excel Export")

with st.sidebar:
    st.header("⚙️ Live App Controls")
    location_input = st.text_input("1. City / Area or Coordinates (Lat, Lon)", value=DEFAULT_LOCATION)

    # लाइव ऐप के अंदर से ही नई कैटेगरी जोड़ने की सुविधा
    with st.expander("➕ Add New Category Live (No Coding Needed)"):
        new_cat_name = st.text_input("New Category Name (e.g., Bakeries, Schools)")
        osm_key_val = st.selectbox(
            "Business Type Match",
            options=[
                '"shop"',
                '"amenity"="school"',
                '"amenity"="bank"',
                '"shop"="bakery"',
                '"shop"="clothes"',
                '"amenity"="restaurant"',
            ],
        )
        if st.button("Add Category to App"):
            if new_cat_name.strip():
                st.session_state.custom_categories[new_cat_name.strip()] = [osm_key_val]
                st.success(f"Added '{new_cat_name.strip()}'!")

    selected_categories = st.multiselect(
        "2. Select Business Categories",
        options=list(st.session_state.custom_categories.keys()),
        default=list(st.session_state.custom_categories.keys())[:3],
    )
    radius_km = st.slider("3. Search Radius (km)", 1, 10, DEFAULT_RADIUS_KM)
    run_agent = st.button("🚀 Run AI Scraper Agent", type="primary", use_container_width=True)

if run_agent:
    if not location_input.strip() or not selected_categories:
        st.warning("Please enter a location and select at least one category.")
    else:
        with st.spinner("Running LangGraph Multi-Agent Pipeline..."):
            # डायनामिक कैटेगरी को सिंक करना
            CATEGORY_TAGS.update(st.session_state.custom_categories)
            agent = build_agent_graph()
            result = agent.invoke(
                {
                    "location_input": location_input,
                    "lat": 0.0,
                    "lon": 0.0,
                    "resolved_address": "",
                    "categories": selected_categories,
                    "radius_meters": radius_km * 1000,
                    "raw_items": [],
                    "final_records": [],
                    "logs": [],
                }
            )
            st.session_state.agent_logs = result["logs"]
            st.session_state.resolved_loc = result["resolved_address"]
            records = result["final_records"]
            st.session_state.scraped_df = pd.DataFrame(records) if records else pd.DataFrame()

if st.session_state.agent_logs:
    with st.expander("🤖 LangGraph Execution Trace", expanded=False):
        for log in st.session_state.agent_logs:
            st.write(log)

if st.session_state.scraped_df is not None:
    if not st.session_state.scraped_df.empty:
        st.success(f"Found {len(st.session_state.scraped_df)} businesses near **{st.session_state.resolved_loc}**")
        st.info("💡 आप नीचे दी गई टेबल में किसी भी सेल पर डबल-क्लिक करके लाइव बदलाव (Edit) कर सकती हैं और अपडेटेड फ़ाइल डाउनलोड कर सकती हैं:")

        # लाइव ऐप के अंदर ही डेटा को एडिट करने की सुविधा
        edited_df = st.data_editor(st.session_state.scraped_df, num_rows="dynamic", use_container_width=True)

        excel_buffer = BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            edited_df.to_excel(writer, index=False, sheet_name="Businesses")

        c1, c2, c3 = st.columns(3)
        c1.download_button(
            "📥 Download JSON",
            data=edited_df.to_json(orient="records", indent=2, force_ascii=False),
            file_name="businesses.json",
            mime="application/json",
            use_container_width=True,
        )
        c2.download_button(
            "📥 Download CSV",
            data=edited_df.to_csv(index=False).encode("utf-8"),
            file_name="businesses.csv",
            mime="text/csv",
            use_container_width=True,
        )
        c3.download_button(
            "📊 Download Excel (.xlsx)",
            data=excel_buffer.getvalue(),
            file_name="businesses.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    else:
        st.info("No businesses found in this radius. Try increasing the radius to 5 km or searching 'Jaipur'.")

