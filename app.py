import json
from io import BytesIO
import pandas as pd
import streamlit as st
from agent_pipeline import build_agent_graph
from config import CATEGORY_TAGS, DEFAULT_LOCATION, DEFAULT_RADIUS_KM

st.set_page_config(page_title="Location Business Scraper Agent", page_icon="📍", layout="wide")

st.title("📍 Location-Based Business Data Scraper Agent")
st.caption("Powered by Python • LangGraph • Pydantic • OpenStreetMap API • Streamlit")

with st.sidebar:
    st.header("⚙️ Search Settings")
    location_input = st.text_input("City / Area or Coordinates (Lat, Lon)", value=DEFAULT_LOCATION)
    selected_categories = st.multiselect(
        "Select Business Categories",
        options=list(CATEGORY_TAGS.keys()),
        default=["Gyms & Fitness", "Jewellery Shops", "Restaurants & Cafes"],
    )
    radius_km = st.slider("Search Radius (km)", 1, 10, DEFAULT_RADIUS_KM)
    run_agent = st.button("🚀 Run AI Scraper Agent", type="primary", use_container_width=True)

if run_agent:
    if not location_input.strip() or not selected_categories:
        st.warning("Please enter a location and select at least one category.")
    else:
        with st.spinner("Running LangGraph Multi-Agent Pipeline..."):
            agent = build_agent_graph()
            initial_state = {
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
            result = agent.invoke(initial_state)

        with st.expander("🤖 LangGraph Execution Trace (Mentor Demo)", expanded=True):
            for log in result["logs"]:
                st.write(log)

        records = result["final_records"]
        if records:
            df = pd.DataFrame(records)
            st.success(f"Extracted {len(df)} businesses near **{result['resolved_address']}**")
            st.dataframe(df, use_container_width=True)

            # Excel Bytes तैयार करना
            excel_buffer = BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name="Businesses")

            c1, c2, c3 = st.columns(3)
            c1.download_button(
                "📥 Download JSON",
                data=json.dumps(records, indent=2, ensure_ascii=False),
                file_name="businesses.json",
                mime="application/json",
                use_container_width=True,
            )
            c2.download_button(
                "📥 Download CSV",
                data=df.to_csv(index=False).encode("utf-8"),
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
            st.info("No businesses found in this radius. Try increasing radius to 5 km or searching 'Jaipur'.")
