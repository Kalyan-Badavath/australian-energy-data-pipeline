import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# page comfiguration

st.set_page_config(
    page_title="Australian Energy Market Dashboard",
    page_icon="⚡",
    layout="wide",
)
# project / environment

project_root = Path(__file__).resolve().parent.parent
load_dotenv(project_root / ".env")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

required_variables = {
    "DB_HOST": DB_HOST,
    "DB_PORT": DB_PORT,
    "DB_NAME": DB_NAME,
    "DB_USER": DB_USER,
    "DB_PASSWORD": DB_PASSWORD,
}

missing_variables = [
    key
    for key, value in required_variables.items()
    if not value
]

if missing_variables:

    st.error(
        "Missing database environment variables: "
        + ", ".join(missing_variables)
    )

    st.stop()
# database connection

@st.cache_resource
def get_engine():

    database_url = (
        f"postgresql+psycopg2://"
        f"{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    return create_engine(
        database_url,
        pool_pre_ping=True,
    )

engine = get_engine()
# database metadata

@st.cache_data(ttl=300)
def get_database_info():

    query = text(
        """
        SELECT
            MIN(settlement_date) AS min_date,
            MAX(settlement_date) AS max_date,
            COUNT(*) AS total_records
        FROM regional_prices;
        """
    )

    return pd.read_sql(
        query,
        engine,
    )

@st.cache_data(ttl=300)
def get_regions():

    query = text(
        """
        SELECT DISTINCT region_id
        FROM regional_prices
        ORDER BY region_id;
        """
    )

    df = pd.read_sql(
        query,
        engine,
    )

    return df["region_id"].tolist()
# load filtered data

@st.cache_data(ttl=300)
def load_data(
    start_date,
    end_date,
    regions,
):

    if not regions:
        return pd.DataFrame()

    placeholders = []

    parameters = {
        "start_date": start_date,
        "end_date": end_date,
    }

    for index, region in enumerate(regions):

        key = f"region_{index}"

        placeholders.append(
            f":{key}"
        )

        parameters[key] = region

    region_sql = ", ".join(
        placeholders
    )

    query = text(
        f"""
        SELECT
            settlement_date,
            region_id,
            rrp,
            total_demand,
            dispatchable_generation,
            dispatchable_load,
            net_interchange
        FROM regional_prices
        WHERE settlement_date >= :start_date
          AND settlement_date < :end_date
          AND region_id IN ({region_sql})
        ORDER BY settlement_date, region_id;
        """
    )

    return pd.read_sql(
        query,
        engine,
        params=parameters,
    )
# header

st.title(
    "⚡ Australian Energy Market Dashboard"
)

st.caption(
    "Australian National Electricity Market "
    "regional price and demand analytics"
)

# connect database 
try:

    database_info = (
        get_database_info()
    )

    regions = get_regions()

except Exception as error:

    st.error(
        "Could not connect to PostgreSQL."
    )

    st.exception(error)

    st.stop()

min_timestamp = pd.to_datetime(
    database_info.loc[0, "min_date"]
)

max_timestamp = pd.to_datetime(
    database_info.loc[0, "max_date"]
)

total_database_records = int(
    database_info.loc[
        0,
        "total_records"
    ]
)
# sidebar

st.sidebar.header(
    "Dashboard Filters"
)

selected_regions = (
    st.sidebar.multiselect(
        "Regions",
        options=regions,
        default=regions,
    )
)

date_range = (
    st.sidebar.date_input(
        "Date range",
        value=(
            min_timestamp.date(),
            max_timestamp.date(),
        ),
        min_value=min_timestamp.date(),
        max_value=max_timestamp.date(),
    )
)
# validate date range

if (
    not isinstance(date_range, (tuple, list))
    or len(date_range) != 2
):

    st.info(
        "Select both a start and end date."
    )

    st.stop()

start_date = pd.Timestamp(
    date_range[0]
)

# Add one day because SQL uses
# settlement_date < end_date

end_date = (
    pd.Timestamp(
        date_range[1]
    )
    + pd.Timedelta(days=1)
)

if not selected_regions:

    st.warning(
        "Select at least one region."
    )

    st.stop()

# load data

with st.spinner(
    "Loading market data from PostgreSQL..."
):

    df = load_data(
        start_date,
        end_date,
        selected_regions,
    )

if df.empty:

    st.warning(
        "No records found for the selected filters."
    )

    st.stop()

df["settlement_date"] = pd.to_datetime(
    df["settlement_date"]
)
# database summary

st.subheader(
    "Market Overview"
)

average_price = (
    df["rrp"].mean()
)

maximum_price = (
    df["rrp"].max()
)

minimum_price = (
    df["rrp"].min()
)

average_demand = (
    df["total_demand"].mean()
)

col1, col2, col3, col4 = (
    st.columns(4)
)

col1.metric(
    "Average Price",
    f"${average_price:,.2f}/MWh",
)

col2.metric(
    "Maximum Price",
    f"${maximum_price:,.2f}/MWh",
)

col3.metric(
    "Minimum Price",
    f"${minimum_price:,.2f}/MWh",
)

col4.metric(
    "Average Demand",
    f"{average_demand:,.0f} MW",
)

col5, col6, col7 = (
    st.columns(3)
)

col5.metric(
    "Filtered Records",
    f"{len(df):,}",
)

col6.metric(
    "Database Records",
    f"{total_database_records:,}",
)

col7.metric(
    "Regions Selected",
    len(selected_regions),
)
# price trend

st.divider()

st.subheader(
    "Electricity Price Trend"
)

price_chart = px.line(
    df,
    x="settlement_date",
    y="rrp",
    color="region_id",
    labels={
        "settlement_date": "Time",
        "rrp": "Price ($/MWh)",
        "region_id": "Region",
    },
)

price_chart.update_layout(
    xaxis_title="Time",
    yaxis_title="Price ($/MWh)",
    legend_title="Region",
)

st.plotly_chart(
    price_chart,
    use_container_width=True,
)
# demand trend

st.subheader(
    "Electricity Demand Trend"
)

demand_chart = px.line(
    df,
    x="settlement_date",
    y="total_demand",
    color="region_id",
    labels={
        "settlement_date": "Time",
        "total_demand": "Demand (MW)",
        "region_id": "Region",
    },
)

demand_chart.update_layout(
    xaxis_title="Time",
    yaxis_title="Demand (MW)",
    legend_title="Region",
)

st.plotly_chart(
    demand_chart,
    use_container_width=True,
)
# regional comparision

st.divider()

st.subheader(
    "Regional Comparison"
)

regional_summary = (
    df.groupby(
        "region_id",
        as_index=False,
    )
    .agg(
        average_price=(
            "rrp",
            "mean",
        ),
        maximum_price=(
            "rrp",
            "max",
        ),
        minimum_price=(
            "rrp",
            "min",
        ),
        average_demand=(
            "total_demand",
            "mean",
        ),
    )
)

comparison_col1, comparison_col2 = (
    st.columns(2)
)

with comparison_col1:

    price_comparison = px.bar(
        regional_summary,
        x="region_id",
        y="average_price",
        title="Average Price by Region",
        labels={
            "region_id": "Region",
            "average_price":
                "Average Price ($/MWh)",
        },
    )

    st.plotly_chart(
        price_comparison,
        use_container_width=True,
    )

with comparison_col2:

    demand_comparison = px.bar(
        regional_summary,
        x="region_id",
        y="average_demand",
        title="Average Demand by Region",
        labels={
            "region_id": "Region",
            "average_demand":
                "Average Demand (MW)",
        },
    )

    st.plotly_chart(
        demand_comparison,
        use_container_width=True,
    )
# extreme price events

st.divider()

st.subheader(
    "Extreme Price Events"
)

extreme_threshold = (
    st.slider(
        "High-price threshold ($/MWh)",
        min_value=100,
        max_value=5000,
        value=300,
        step=100,
    )
)

extreme_events = (
    df[
        df["rrp"]
        >= extreme_threshold
    ]
    .sort_values(
        "rrp",
        ascending=False,
    )
)

event_col1, event_col2 = (
    st.columns(2)
)

event_col1.metric(
    "High-Price Intervals",
    f"{len(extreme_events):,}",
)

if len(df) > 0:

    extreme_percentage = (
        len(extreme_events)
        / len(df)
        * 100
    )

else:

    extreme_percentage = 0

event_col2.metric(
    "Share of Selected Data",
    f"{extreme_percentage:.2f}%",
)

if extreme_events.empty:

    st.success(
        "No intervals exceeded the selected threshold."
    )

else:

    st.dataframe(
        extreme_events[
            [
                "settlement_date",
                "region_id",
                "rrp",
                "total_demand",
            ]
        ].head(100),
        use_container_width=True,
        hide_index=True,
    )

# price distribution

st.divider()

st.subheader(
    "Price Distribution"
)

distribution_chart = px.box(
    df,
    x="region_id",
    y="rrp",
    labels={
        "region_id": "Region",
        "rrp": "Price ($/MWh)",
    },
)

st.plotly_chart(
    distribution_chart,
    use_container_width=True,
)
#regional summary table

st.subheader(
    "Regional Statistics"
)

display_summary = (
    regional_summary.copy()
)

display_summary[
    "average_price"
] = display_summary[
    "average_price"
].round(2)

display_summary[
    "maximum_price"
] = display_summary[
    "maximum_price"
].round(2)


display_summary[
    "minimum_price"
] = display_summary[
    "minimum_price"
].round(2)

display_summary[
    "average_demand"
] = display_summary[
    "average_demand"
].round(2)

display_summary = (
    display_summary.rename(
        columns={
            "region_id":
                "Region",

            "average_price":
                "Average Price ($/MWh)",

            "maximum_price":
                "Maximum Price ($/MWh)",

            "minimum_price":
                "Minimum Price ($/MWh)",

            "average_demand":
                "Average Demand (MW)",
        }
    )
)

st.dataframe(
    display_summary,
    use_container_width=True,
    hide_index=True,
)

# raw data

st.divider()

with st.expander(
    "View Market Data"
):

    st.dataframe(
        df.sort_values(
            "settlement_date",
            ascending=False,
        ).head(1000),
        use_container_width=True,
        hide_index=True,
    )

# footer

st.caption(
    f"Database coverage: "
    f"{min_timestamp:%d %b %Y} to "
    f"{max_timestamp:%d %b %Y} | "
    f"{total_database_records:,} records"
)