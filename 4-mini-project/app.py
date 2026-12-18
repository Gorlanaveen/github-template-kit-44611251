import json
import os
from pathlib import Path
from typing import Any, Dict, Tuple

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

REQUIRED_COLUMNS = [
    "trip_id",
    "pickup_zone",
    "drop_zone",
    "start_time",
    "distance_km",
    "fare",
    "rating",
    "cancelled",
]

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def get_groq_api_key() -> str:
    """Read GROQ_API_KEY from st.secrets first, falling back to environment/.env."""
    try:
        if "GROQ_API_KEY" in st.secrets and st.secrets["GROQ_API_KEY"]:
            return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "").strip()


def load_prompt_template(filename: str) -> str:
    prompt_path = Path(__file__).resolve().parent / "prompt" / filename
    if not prompt_path.exists():
        raise FileNotFoundError(f"Missing prompt file: {prompt_path}")
    return prompt_path.read_text(encoding="utf-8")


def validate_and_load_csv(uploaded_file) -> Tuple[pd.DataFrame | None, str | None]:
    """Validate non-empty CSV and required columns."""
    if uploaded_file is None:
        return None, "No file uploaded."

    try:
        df = pd.read_csv(uploaded_file)
    except pd.errors.EmptyDataError:
        return None, "The uploaded CSV file is empty."
    except Exception as exc:
        return None, f"Could not read CSV file: {exc}"

    if df.empty:
        return None, "The uploaded CSV contains 0 rows."

    df.columns = [str(c).strip() for c in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return None, f"Missing required columns: {', '.join(missing)}"

    return df, None


def filter_outliers(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    CRITICAL AI RULE:
    Exclude and count trips where distance_km == 0 OR fare_per_km > 3x median
    before running analysis.
    """
    work = df.copy()
    work["distance_km"] = pd.to_numeric(work["distance_km"], errors="coerce")
    work["fare"] = pd.to_numeric(work["fare"], errors="coerce")
    work["rating"] = pd.to_numeric(work["rating"], errors="coerce")
    work["cancelled_clean"] = work["cancelled"].astype(str).str.strip().str.lower()

    work["start_dt"] = pd.to_datetime(work["start_time"], errors="coerce")
    work["hour"] = work["start_dt"].dt.hour

    valid_dist_mask = work["distance_km"].notna() & (work["distance_km"] > 0)
    work["fare_per_km"] = float("nan")
    work.loc[valid_dist_mask, "fare_per_km"] = (
        work.loc[valid_dist_mask, "fare"] / work.loc[valid_dist_mask, "distance_km"]
    )
    work["fare_per_km"] = pd.to_numeric(work["fare_per_km"], errors="coerce")

    positive_fpk = work.loc[valid_dist_mask & work["fare_per_km"].notna(), "fare_per_km"]
    median_fpk = float(positive_fpk.median()) if not positive_fpk.empty else 0.0
    upper_threshold = 3.0 * median_fpk

    zero_dist_mask = work["distance_km"].isna() | (work["distance_km"] <= 0)
    high_fpk_mask = (~zero_dist_mask) & (work["fare_per_km"] > upper_threshold)
    outlier_mask = zero_dist_mask | high_fpk_mask

    reasons = []
    for idx in work.index:
        if zero_dist_mask.loc[idx]:
            reasons.append("distance_km is 0 or invalid")
        elif high_fpk_mask.loc[idx]:
            reasons.append(f"fare_per_km > 3x median ({upper_threshold:.2f} INR/km)")
        else:
            reasons.append("")
    work["exclusion_reason"] = reasons

    excluded_df = work[outlier_mask].copy()
    clean_df = work[~outlier_mask].copy()

    outlier_summary = {
        "total_uploaded_rows": int(len(work)),
        "excluded_count": int(len(excluded_df)),
        "remaining_valid_rows": int(len(clean_df)),
        "zero_or_invalid_distance_count": int(zero_dist_mask.sum()),
        "above_3x_median_fare_per_km_count": int(high_fpk_mask.sum()),
        "median_fare_per_km_inr": round(median_fpk, 2),
        "threshold_3x_median_inr": round(upper_threshold, 2),
    }
    return clean_df, excluded_df, outlier_summary


def compute_analytics(clean_df: pd.DataFrame, outlier_summary: Dict[str, Any]) -> Dict[str, Any]:
    """Compute all counts, totals, averages, and rates strictly via pandas."""
    if clean_df.empty:
        return {"error": "No valid trips remain after outlier exclusion."}

    total_trips = int(len(clean_df))
    is_cancelled = clean_df["cancelled_clean"] == "yes"
    cancelled_count = int(is_cancelled.sum())
    cancellation_rate_pct = round((cancelled_count / total_trips) * 100, 2)

    cancelled_with_fare_count = int((is_cancelled & (clean_df["fare"].fillna(0) > 0)).sum())

    rated_df = clean_df[clean_df["rating"].between(1, 5, inclusive="both")]
    rated_count = int(len(rated_df))
    low_rating_count = int((rated_df["rating"] <= 2).sum())
    low_rating_share_pct = round((low_rating_count / rated_count) * 100, 2) if rated_count > 0 else 0.0
    avg_rating = round(float(rated_df["rating"].mean()), 2) if rated_count > 0 else None

    completed_df = clean_df[~is_cancelled]
    avg_fare_per_km = (
        round(float(completed_df["fare_per_km"].mean()), 2)
        if not completed_df.empty
        else round(float(clean_df["fare_per_km"].mean()), 2)
    )
    median_fare_per_km = (
        round(float(completed_df["fare_per_km"].median()), 2)
        if not completed_df.empty
        else round(float(clean_df["fare_per_km"].median()), 2)
    )

    trips_by_hour = (
        clean_df.dropna(subset=["hour"])
        .groupby("hour", as_index=False)
        .agg(
            trip_count=("trip_id", "count"),
            avg_fare_per_km=("fare_per_km", "mean"),
            cancellations=("cancelled_clean", lambda s: int((s == "yes").sum())),
        )
        .sort_values("hour")
    )
    trips_by_hour["hour"] = trips_by_hour["hour"].astype(int)
    trips_by_hour["avg_fare_per_km"] = trips_by_hour["avg_fare_per_km"].round(2)
    trips_by_hour["cancellation_rate_pct"] = (
        (trips_by_hour["cancellations"] / trips_by_hour["trip_count"]) * 100
    ).round(2)

    trips_by_zone = (
        clean_df.groupby("pickup_zone", as_index=False)
        .agg(
            trip_count=("trip_id", "count"),
            avg_fare_per_km=("fare_per_km", "mean"),
            cancellations=("cancelled_clean", lambda s: int((s == "yes").sum())),
            avg_rating=("rating", "mean"),
        )
        .sort_values("trip_count", ascending=False)
    )
    trips_by_zone["avg_fare_per_km"] = trips_by_zone["avg_fare_per_km"].round(2)
    trips_by_zone["cancellation_rate_pct"] = (
        (trips_by_zone["cancellations"] / trips_by_zone["trip_count"]) * 100
    ).round(2)
    trips_by_zone["avg_rating"] = trips_by_zone["avg_rating"].round(2)

    hour_zone_df = (
        clean_df.dropna(subset=["hour"])
        .groupby(["hour", "pickup_zone"], as_index=False)
        .agg(
            trip_count=("trip_id", "count"),
            avg_fare_per_km=("fare_per_km", "mean"),
            cancellations=("cancelled_clean", lambda s: int((s == "yes").sum())),
        )
    )
    hour_zone_df["hour"] = hour_zone_df["hour"].astype(int)
    hour_zone_df["avg_fare_per_km"] = hour_zone_df["avg_fare_per_km"].round(2)

    top_hour_zones = hour_zone_df.sort_values("trip_count", ascending=False).head(10)

    return {
        "outlier_summary": outlier_summary,
        "kpis": {
            "valid_trips": total_trips,
            "completed_trips": int(len(completed_df)),
            "cancelled_trips": cancelled_count,
            "cancellation_rate_pct": cancellation_rate_pct,
            "cancelled_with_fare_count": cancelled_with_fare_count,
            "rated_trips": rated_count,
            "low_rating_trips_lte_2": low_rating_count,
            "low_rating_share_pct": low_rating_share_pct,
            "average_rating": avg_rating,
            "average_fare_per_km_inr": avg_fare_per_km,
            "median_fare_per_km_inr": median_fare_per_km,
        },
        "trips_by_hour": trips_by_hour,
        "trips_by_zone": trips_by_zone,
        "hour_zone_df": hour_zone_df,
        "top_hour_zones": top_hour_zones,
    }


def compute_route_lookup(clean_df: pd.DataFrame, pickup_zone: str, drop_zone: str) -> Dict[str, Any] | None:
    """Compute distance (km) and fare (INR) stats for a pickup_zone -> drop_zone pair."""
    route_df = clean_df[
        (clean_df["pickup_zone"] == pickup_zone) & (clean_df["drop_zone"] == drop_zone)
    ]
    if route_df.empty:
        return None

    completed_route = route_df[route_df["cancelled_clean"] != "yes"]
    stats_source = completed_route if not completed_route.empty else route_df

    return {
        "total_trips": int(len(route_df)),
        "completed_trips": int(len(completed_route)),
        "cancelled_trips": int((route_df["cancelled_clean"] == "yes").sum()),
        "avg_distance_km": round(float(stats_source["distance_km"].mean()), 2),
        "min_distance_km": round(float(stats_source["distance_km"].min()), 2),
        "max_distance_km": round(float(stats_source["distance_km"].max()), 2),
        "avg_fare_inr": round(float(stats_source["fare"].mean()), 2),
        "min_fare_inr": round(float(stats_source["fare"].min()), 2),
        "max_fare_inr": round(float(stats_source["fare"].max()), 2),
        "avg_fare_per_km_inr": round(float(stats_source["fare_per_km"].mean()), 2),
        "trips_table": route_df[
            ["trip_id", "start_time", "distance_km", "fare", "fare_per_km", "rating", "cancelled"]
        ],
    }


def serialize_stats_for_llm(analytics: Dict[str, Any]) -> str:
    """Send ONLY aggregated tables and KPIs—never the raw CSV."""
    payload = {
        "outlier_summary": analytics["outlier_summary"],
        "overall_kpis": analytics["kpis"],
        "trips_by_hour": analytics["trips_by_hour"].to_dict(orient="records"),
        "trips_by_pickup_zone": analytics["trips_by_zone"].to_dict(orient="records"),
        "top_10_hour_x_zone_hotspots": analytics["top_hour_zones"].to_dict(orient="records"),
    }
    return json.dumps(payload, indent=2)


def call_groq(prompt_text: str, api_key: str, model_name: str) -> Tuple[str | None, str | None]:
    """Call Groq API with robust error and empty-output validation."""
    if not api_key:
        return None, "GROQ_API_KEY is missing. Set it in .env or Streamlit Secrets."

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise ride-hailing operations analyst. Rely strictly on provided statistics.",
                },
                {"role": "user", "content": prompt_text},
            ],
            temperature=0.2,
            max_tokens=1000,
        )
        content = response.choices[0].message.content if response.choices else ""
        if not content or not content.strip():
            return None, "The AI model returned an empty response. Please try again."
        return content.strip(), None
    except Exception as exc:
        return None, f"Groq API error: {exc}"


def main() -> None:
    st.set_page_config(page_title="Ride-Hailing Trip Analyzer", layout="wide")
    st.title("Ride-Hailing Trip Analyzer")
    st.caption(
        "Upload trip logs to detect demand peaks, fare patterns, service issues, "
        "and generate a grounded AI operations brief."
    )

    with st.sidebar:
        st.header("Configuration")
        model_name = st.text_input("Groq Model ID", value=DEFAULT_MODEL)
        api_key = get_groq_api_key()
        if api_key:
            st.success("GROQ_API_KEY loaded")
        else:
            st.warning("GROQ_API_KEY not found in st.secrets or .env")

        st.markdown("---")
        st.markdown("**Required CSV Columns:**")
        st.code(", ".join(REQUIRED_COLUMNS))

    uploaded_file = st.file_uploader("Upload Trip CSV (`trips.csv`)", type=["csv"])

    if uploaded_file is None:
        st.info("Upload a CSV file (minimum 300 rows recommended) to begin analysis.")
        return

    raw_df, val_error = validate_and_load_csv(uploaded_file)
    if val_error:
        st.error(val_error)
        return

    st.subheader("1. Raw Dataset Preview")
    st.write(f"Uploaded rows: **{len(raw_df)}**")
    st.dataframe(raw_df.head(20))

    clean_df, excluded_df, outlier_summary = filter_outliers(raw_df)

    st.subheader("2. Outlier Detection & Exclusion Summary")
    o_col1, o_col2, o_col3, o_col4 = st.columns(4)
    o_col1.metric("Excluded Trips", outlier_summary["excluded_count"])
    o_col2.metric("Zero / Invalid Distance", outlier_summary["zero_or_invalid_distance_count"])
    o_col3.metric("> 3x Median Fare/km", outlier_summary["above_3x_median_fare_per_km_count"])
    o_col4.metric("Valid Trips Analyzed", outlier_summary["remaining_valid_rows"])

    st.caption(
        f"Median fare/km: ₹{outlier_summary['median_fare_per_km_inr']} | "
        f"3x Outlier Cutoff: ₹{outlier_summary['threshold_3x_median_inr']}/km"
    )

    if not excluded_df.empty:
        with st.expander(f"View {len(excluded_df)} Excluded Outlier Trips & Reasons"):
            cols_to_show = [
                "trip_id",
                "pickup_zone",
                "drop_zone",
                "start_time",
                "distance_km",
                "fare",
                "exclusion_reason",
            ]
            st.dataframe(excluded_df[cols_to_show])

    analytics = compute_analytics(clean_df, outlier_summary)
    if "error" in analytics:
        st.error(analytics["error"])
        return

    kpis = analytics["kpis"]
    st.subheader("3. Key Operational Metrics (Computed via Pandas)")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Avg Fare / km (INR)", f"₹{kpis['average_fare_per_km_inr']}")
    k2.metric("Cancellation Rate", f"{kpis['cancellation_rate_pct']}%")
    k3.metric("Low-Rating Share (<= 2)", f"{kpis['low_rating_share_pct']}%")
    k4.metric("Average Rating", f"{kpis['average_rating'] or 'N/A'} / 5")

    if kpis["cancelled_with_fare_count"] > 0:
        st.info(
            f"Note: {kpis['cancelled_with_fare_count']} valid cancelled trip(s) included a non-zero cancellation fare."
        )

    st.subheader("4. Demand & Fare Visualizations")
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("**Hour × Pickup Zone Demand Heatmap**")
        hz_df = analytics["hour_zone_df"]
        if hz_df.empty:
            st.warning("No valid timestamp/zone rows available for heatmap.")
        else:
            pivot_hz = hz_df.pivot(index="pickup_zone", columns="hour", values="trip_count").fillna(0)
            st.dataframe(pivot_hz)
            try:
                heatmap = (
                    alt.Chart(hz_df)
                    .mark_rect()
                    .encode(
                        x=alt.X("hour:O", title="Hour of Day (0-23)"),
                        y=alt.Y("pickup_zone:N", title="Pickup Zone"),
                        color=alt.Color("trip_count:Q", title="Trips"),
                        tooltip=["hour", "pickup_zone", "trip_count", "avg_fare_per_km", "cancellations"],
                    )
                    .properties(height=280)
                )
                st.altair_chart(heatmap)
            except Exception as chart_exc:
                st.caption(f"Heatmap chart fallback active: {chart_exc}")

    with chart_col2:
        st.markdown("**Average Fare per km by Pickup Zone (INR)**")
        zone_df = analytics["trips_by_zone"]
        if zone_df.empty:
            st.warning("No valid zone rows available for fare chart.")
        else:
            st.bar_chart(zone_df.set_index("pickup_zone")["avg_fare_per_km"])

    with st.expander("View Computed Summary Tables"):
        st.markdown("**Trips by Hour**")
        st.dataframe(analytics["trips_by_hour"])
        st.markdown("**Trips by Pickup Zone**")
        st.dataframe(analytics["trips_by_zone"])

    st.subheader("4B. Route Lookup (From Place → To Place)")
    pickup_options = sorted(clean_df["pickup_zone"].dropna().unique().tolist())
    drop_options = sorted(clean_df["drop_zone"].dropna().unique().tolist())

    r_col1, r_col2 = st.columns(2)
    with r_col1:
        selected_pickup = st.selectbox("From (Pickup Zone)", pickup_options, index=0)
    with r_col2:
        default_drop_idx = 1 if len(drop_options) > 1 and drop_options[0] == selected_pickup else 0
        selected_drop = st.selectbox("To (Drop Zone)", drop_options, index=default_drop_idx)

    route_stats = compute_route_lookup(clean_df, selected_pickup, selected_drop)
    if route_stats is None:
        st.warning(f"No valid trips found from **{selected_pickup}** to **{selected_drop}**.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Trips on Route", route_stats["total_trips"])
        m2.metric("Avg Distance", f"{route_stats['avg_distance_km']} km")
        m3.metric("Avg Fare", f"₹{route_stats['avg_fare_inr']}")
        m4.metric("Avg Fare / km", f"₹{route_stats['avg_fare_per_km_inr']}")

        st.caption(
            f"Distance range: {route_stats['min_distance_km']}–{route_stats['max_distance_km']} km | "
            f"Fare range: ₹{route_stats['min_fare_inr']}–₹{route_stats['max_fare_inr']} | "
            f"Completed: {route_stats['completed_trips']}, Cancelled: {route_stats['cancelled_trips']}"
        )
        with st.expander(f"View matching trips ({selected_pickup} → {selected_drop})"):
            st.dataframe(route_stats["trips_table"])

    st.subheader("5. AI Operations Brief & Driver Allocation")
    stats_payload = serialize_stats_for_llm(analytics)

    if "operations_brief" not in st.session_state:
        st.session_state["operations_brief"] = ""

    if st.button("Generate Operations Brief", type="primary"):
        try:
            brief_template = load_prompt_template("operations_brief.txt")
            prompt_text = brief_template.format(stats_payload=stats_payload)
        except Exception as exc:
            st.error(f"Prompt template error: {exc}")
            prompt_text = None

        if prompt_text:
            with st.spinner("Generating grounded operations brief via Groq..."):
                brief_text, api_err = call_groq(prompt_text, api_key, model_name)
                if api_err:
                    st.error(api_err)
                else:
                    st.session_state["operations_brief"] = brief_text

    if st.session_state["operations_brief"]:
        st.markdown(st.session_state["operations_brief"])
        st.download_button(
            label="Download Operations Brief (.md)",
            data=st.session_state["operations_brief"],
            file_name="operations_brief.md",
            mime="text/markdown",
        )

    st.subheader("6. Analyst Follow-Up Q&A (Table-Grounded)")
    user_question = st.text_input(
        "Ask a follow-up question about peaks, fares, cancellations, or ratings:",
        placeholder="e.g., Which pickup zone has the highest cancellation rate, and how does its fare/km compare?",
    )

    if st.button("Ask AI"):
        if not user_question.strip():
            st.warning("Please enter a question first.")
        else:
            try:
                qa_template = load_prompt_template("followup_qa.txt")
                qa_prompt = qa_template.format(
                    stats_payload=stats_payload,
                    question=user_question.strip(),
                )
            except Exception as exc:
                st.error(f"Prompt template error: {exc}")
                qa_prompt = None

            if qa_prompt:
                with st.spinner("Querying computed tables..."):
                    answer_text, api_err = call_groq(qa_prompt, api_key, model_name)
                    if api_err:
                        st.error(api_err)
                    else:
                        st.markdown(answer_text)


if __name__ == "__main__":
    main()