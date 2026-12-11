from pathlib import Path
import pandas as pd
import streamlit as st
import yaml
import altair as alt

from dashboard_data import complete_cycles, history

BASE = Path(__file__).resolve().parents[1]

st.set_page_config(
    page_title="OSPF Supervision",
    layout="wide"
)


@st.fragment(run_every="30s")
def dashboard():

    st.title("OSPF Network Supervision")
    st.caption(
        "Read-only monitoring dashboard | "
        "Automatic refresh every 30 seconds"
    )

    # Load router inventory
    with (BASE / "inventory/routers.yaml").open() as file:
        routers = [
            router["name"]
            for router in yaml.safe_load(file)["routers"]
        ]

    # Load monitoring results
    try:
        csv_file = BASE / "logs/monitoring.csv"

        # Use demonstration data if live data is unavailable
        if not csv_file.exists():
            csv_file = BASE / "demo_monitoring.csv"
            st.info("Displaying recorded demonstration data.")

        raw = pd.read_csv(csv_file)
        data = complete_cycles(raw, routers)

    except (OSError, ValueError, KeyError) as error:
        st.error(f"Cannot read monitoring data: {error}")
        return

    if data.empty:
        st.warning("No complete monitoring cycle available.")
        return

    if len(data) != len(raw):
        st.warning("Incomplete or invalid cycles were excluded.")

    # Calculate monitoring summary
    summary = history(data)
    latest = summary.iloc[-1]

    st.caption(
        f"Latest complete cycle: {summary.index[-1]}"
        " (cycle start, not live status)"
    )

    # Global indicators
    a, b, c, d = st.columns(4)

    a.metric("Verification score", f"{latest['Score']:.0f}%")
    b.metric("PASS", int(latest["PASS"]))
    c.metric("FAIL", int(latest["FAIL"]))
    d.metric("ERROR", int(latest["ERROR"]))

    # Latest router status
    st.subheader("Router status")

    current = data[
        data["Timestamp"] == summary.index[-1]
    ].set_index("Router").reindex(routers)

    st.dataframe(
        current[["Status"]],
        width="stretch"
    )

    # Prepare historical data
    historical = summary.reset_index()

    historical["Timestamp"] = pd.to_datetime(
        historical["Timestamp"]
    )

    historical["Date"] = historical["Timestamp"].dt.date

    # Select monitoring date
    st.subheader("Verification score history (%)")

    dates = sorted(
        historical["Date"].unique(),
        reverse=True
    )

    selected_date = st.selectbox(
        "Select monitoring date",
        dates
    )

    daily = historical[
        historical["Date"] == selected_date
    ]

    # Display measured scores
    chart = alt.Chart(daily).mark_circle(size=70).encode(
        x=alt.X(
            "Timestamp:T",
            title="Time",
            axis=alt.Axis(format="%H:%M:%S")
        ),
        y=alt.Y(
            "Score:Q",
            title="Verification score (%)",
            scale=alt.Scale(domain=[0, 100])
        ),
        color=alt.condition(
            alt.datum.Score == 100,
            alt.value("green"),
            alt.value("red")
        ),
        tooltip=[
            "Timestamp:T",
            "Score:Q",
            "PASS:Q",
            "FAIL:Q",
            "ERROR:Q"
        ]
    ).properties(height=350)

    st.altair_chart(chart, width="stretch")

    # Display anomalies for selected date
    st.subheader("Detected anomalies")

    data["Date"] = pd.to_datetime(
        data["Timestamp"]
    ).dt.date

    anomalies = data[
        (data["Date"] == selected_date)
        & (data["Status"] != "PASS")
    ]

    if anomalies.empty:
        st.success("No anomalies detected.")

    else:
        st.dataframe(
            anomalies[
                ["Timestamp", "Router", "Status"]
            ].sort_values("Timestamp", ascending=False),
            hide_index=True,
            width="stretch"
        )

    st.caption(
        "Score = PASS routers / expected routers. "
        "It is not a measurement of network uptime "
        "or convergence time."
    )


# Start dashboard
dashboard()