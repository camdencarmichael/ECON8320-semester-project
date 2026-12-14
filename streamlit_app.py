## steamlit code

## importing schtuff

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

#layout
st.set_page_config(
    page_title="U.S. Labor Market Dashboard",
    layout="wide"
)

#text displayed at the top of the cool ass dashboard
st.title("U.S. Labor Market Dashboard")

st.write(
    "Explore changes in employment, unemployment, "
    "and workers' experiences across the U.S. labor market."
)

#intro 
st.write(
    "This dashboard was made for the ECON 8320- Tools for "
    "Data Science Final"
)

st.write(
    "Made by Camden Carmichael"
)

#visually separating the introduction from the dashboard
st.divider()

#get the data 
folder = Path(__file__).resolve().parent
data_file = folder / "labor_data.csv"

#read the CSV and turn date back into a date index
df = pd.read_csv(
    data_file,
    index_col="date",
    parse_dates=["date"]
)
#create a complete monthly calendar
monthly_dates = pd.date_range(
    start=df.index.min(),
    end=df.index.max(),
    freq="MS"
)

#missing observations remain missing
df = df.reindex(monthly_dates)
df.index.name = "date"

#calculate changes BEFORE filtering the date range
df["nonfarm_monthly_change"] = df["nonfarm_employment"].diff()

df["unemployment_change_pp"] = df["unemployment_rate"].diff()

df["education_gap_pp"] = (
    df["unemployment_high_school"]
    - df["unemployment_bachelors"]
)


#make readable month labels for the slider
month_options = df.index.strftime("%Y-%m").tolist()

#the sidebar
start_month, end_month = st.sidebar.select_slider(
    "Choose a month range",
    options=month_options,
    value=(month_options[0], month_options[-1])
)

#keep observations within the selected range
filtered_df = df.loc[start_month:end_month].copy()

#make date a regular column for Plotly
chart_data = filtered_df.reset_index()

st.write(f"Showing **{start_month} through {end_month}**.")

#if the selected period contains gaps, explain them
original_columns = [
    "nonfarm_employment",
    "unemployment_rate",
    "u6_rate",
    "part_time_economic",
    "unemployment_high_school",
    "unemployment_bachelors",
    "manufacturing",
    "construction",
    "leisure_hospitality",
    "health_care",
    "government"
]

if filtered_df[original_columns].isna().any().any():
    st.info(
        "Some BLS observations are unavailable. "
        "Missing values remain blank and appear as chart gaps."
    )

## Chart Labels 
readable_names = {
    "nonfarm_employment": "Nonfarm payroll employment",
    "unemployment_rate": "Unemployment rate (U-3)",
    "u6_rate": "Broader labor underutilization (U-6)",
    "part_time_economic": "Part time for economic reasons",
    "unemployment_high_school": "High school graduate, no college",
    "unemployment_bachelors": "Bachelor's degree or higher",
    "manufacturing": "Manufacturing",
    "construction": "Construction",
    "leisure_hospitality": "Leisure and hospitality",
    "health_care": "Health care",
    "government": "Government"
}

# Chart Colors

chart_colors = {
    "Nonfarm payroll employment": "#00269A",
    "Unemployment rate (U-3)": "#0082CA",
    "Broader labor underutilization (U-6)": "#D50057",
    "Part time for economic reasons": "#00A887",
    "High school graduate, no college": "#FF5100",
    "Bachelor's degree or higher": "#4D008C",
    "Manufacturing": "#00269A",
    "Construction": "#FF5100",
    "Leisure and hospitality": "#4D008C",
    "Health care": "#00A887",
    "Government": "#D50057"
}

## LINE CHART FUNCTION
def show_line_chart(data, columns, title, units):

    #date
    plot_data = data[["date"] + columns].copy()

    #rename the selected variables for readable legends
    plot_data = plot_data.rename(columns=readable_names)
    #column names
    y_names = plot_data.columns.drop("date").tolist()
    #create the Plotly figure
    fig = px.line(
        plot_data,
        x="date",
        y=y_names,
        title=title,
        color_discrete_map = chart_colors,
        labels={
            "date": "Month",
            "value": units,
            "variable": "Measure"
        }
    )

    ## thicker lines 
    fig.update_traces(
        line=dict(width=3),
        mode="lines+markers",
        marker=dict(size=5),
        connectgaps=False
    )

    #do not draw a line across missing observations
    fig.update_traces(connectgaps=False)

    #display the figure inside the Streamlit page
    st.plotly_chart(fig, width="stretch")

## COOL asss dashboard tabs
national_tab, industry_tab, workers_tab = st.tabs(
    [
        "National overview",
        "Industry comparisons",
        "Workers and education"
    ]
)

full_data_csv = df.to_csv(
    index=True,
    index_label="date"
).encode("utf-8")

## within the national tab 

with national_tab:

# making nums millions
    chart_data["nonfarm_change_millions"] = (
        chart_data["nonfarm_monthly_change"] / 1000
    )

    show_line_chart(
        chart_data,
        ["nonfarm_change_millions"],
        "U.S. Nonfarm Payroll Employment",
        "Payroll jobs (Millions)"
    )
## cool colors 
    bar_colors = []

    for value in chart_data["nonfarm_change_millions"]:
        if pd.isna(value):
            bar_colors.append("#0082CA")
        elif value > 0:
            bar_colors.append("#00A887")
        elif value < 0:
            bar_colors.append("#D50057")
        else:
            bar_colors.append("#FFC600")

    change_fig = px.bar(
        chart_data,
        x="date",
        y="nonfarm_change_millions",
        title="Monthly Change in Nonfarm Payroll Employment",
        labels={
            "date": "Month",
            "nonfarm_change_millions": "Job change (Millions)"
        }
    )
    change_fig.update_traces(
        marker_color=bar_colors,
        hovertemplate=(
            "Month: %{x|%B %Y}<br>"
            "Job change: %{y:,.3f} million"
            "<extra></extra>"
        )
    )

    st.plotly_chart(change_fig, width="stretch")

    show_line_chart(
        chart_data,
        ["unemployment_rate", "u6_rate"],
        "Unemployment and Labor Underemployment",
        "Percent"
    )

    st.caption(
        "U-6 includes unemployed people and people working part time for economic reasons. "
    )
    with st.expander("About this chart"):
        st.write(
            "Unemployment rate (U-3) measures the share of the "
            "civilian labor force that is unemployed."
        )

        st.write(
            "Broader labor underutilization (U-6) also includes "
            "people marginally attached to the labor force and people "
            "working part time for economic reasons."
        )
    # data download

    st.divider()
    st.subheader("Download the full dataset")
    st.caption(
        "Includes all available months and all 11 series"
    )

    st.download_button(
        label="Download full data (CSV)",
        data=full_data_csv,
        file_name="full_labor_market_data.csv",
        mime="text/csv",
        key="download_national"
    )


# In the industry tab
with industry_tab:

    industry_columns = [
        "manufacturing",
        "construction",
        "leisure_hospitality",
        "health_care",
        "government"
    ]

    #allow users to choose which industries to display
    #the returned list contains the original column names
    selected_industries = st.multiselect(
        "Choose industries to compare",
        options=industry_columns,
        default=industry_columns,
        format_func=lambda name: readable_names[name]
    )

    #Plotly needs at least one selected variable
    if selected_industries:
        #make a separate table for this chart
        #keep the original data and downloads unchanged
        industry_chart_data = chart_data.copy()

        #convert each selected industry from thousands to millions
        for industry in selected_industries:
            industry_chart_data[industry] = (
                industry_chart_data[industry] / 1000
            )

        show_line_chart(
            industry_chart_data,
            selected_industries,
            "Employment Across Selected Industries",
            "Payroll jobs (millions)"
        )

    else:
        st.info("Select at least one industry to display a chart.")
        

    else:
        st.info("Select at least one industry to display a chart.")

    st.caption(
        "This chart compares employment levels. "
    )
# caption
    with st.expander("About this chart"):
        st.write(
            "Compare payroll employment across the selected industries. "
        )

        st.caption(
            "These are employment levels, so larger industries generally "
            "have higher lines."
        )
    #data downlaod 

    st.divider()
    st.subheader("Download the full dataset")
    st.caption(
        "Includes all available months and all 11 series"
    )

    st.download_button(
        label="Download full data (CSV)",
        data=full_data_csv,
        file_name="full_labor_market_data.csv",
        mime="text/csv",
        key="download_industry"
    )


### workers and education tab
with workers_tab:

    #make a clean chart table
    part_time_chart_data = chart_data.copy()

    #convert thousands of people into millions!!!!
    part_time_chart_data["part_time_economic"] = (
        part_time_chart_data["part_time_economic"] / 1000
    )

    show_line_chart(
        chart_data,
        ["part_time_chart_data"],
        "People Working Part Time for Economic Reasons",
        "People (Millions)"
    )

    st.caption(
        "People who want and are available for full-time work "
        "but worked part time for economic reasons."
    )

    with st.expander("About part-time employment"):
        st.write(
            "This measure counts people who want and are available "
            "for full-time work but worked part time for economic "
            "reasons, such as reduced hours or difficulty finding "
            "a full-time job."
        )

    show_line_chart(
        chart_data,
        [
            "unemployment_high_school",
            "unemployment_bachelors"
        ],
        "Unemployment by Education: Adults Age 25 and Older",
        "Unemployment rate (%)"
    )

    st.caption(
        "These education groups cover adults age 25 and older. "
    )
    with st.expander("About the education comparison"):
        st.write(
            "This chart shows unemployment rates for high school graduates "
            "with no college and people with a bachelor's degree "
            "or higher."
        )


    #data download
    st.divider()
    st.subheader("Download the full dataset")
    st.caption(
        "Includes all available months and all 11 series"
    )

    st.download_button(
        label="Download full data (CSV)",
        data=full_data_csv,
        file_name="full_labor_market_data.csv",
        mime="text/csv",
        key="download_workers"
    )


## downloading da data
with st.expander("View the selected data"):
    st.dataframe(chart_data, hide_index=True)

#convert the selected data to CSV text for a download
download_data = chart_data.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download selected data",
    data=download_data,
    file_name="selected_labor_data.csv",
    mime="text/csv"
)


st.divider()
st.caption(
    "Parts of this dashboard were developed with the assistance of AI, particularly debugging code."
    "Data come from the US BLS"
)
