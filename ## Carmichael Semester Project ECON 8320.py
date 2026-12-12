## Carmichael Semester Project ECON 8320- Tools for data science

## part 1 getting the data 

#importing everything
import requests
import pandas as pd
import plotly.express as px
from pathlib import Path


## API url and Key for BLS api V2
url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
api_key = "f743b069e0e74a3a86634d6658da2a8a"

# Our selected variables
series_dict = {
    "CES0000000001": "nonfarm_employment", # Non farm employment, required
    "LNS14000000": "unemployment_rate", # unemploymenr rate required
    "LNS13327709": "u6_rate", # Something Whatver it does 
    "LNS12032194": "part_time_economic", # part time for economic reasons
    "LNS14027660": "unemployment_high_school", # unemployment for highshcool grads
    "LNS14027662": "unemployment_bachelors", # unemployment for BA grads
    "CES3000000001": "manufacturing", # manufacturing job growth
    "CES2000000001": "construction", # Construction job growth
    "CES7000000001": "leisure_hospitality", # Hotel job growth
    "CES6562000101": "health_care", # healthcare job growth
    "CES9000000001": "government" # Government job Growth
}
## actually getting the data from the API 
response = requests.post(
    url,
    json={
        "seriesid": list(series_dict.keys()),
        "startyear": "2024",
        "endyear": "2026",
        "registrationkey": api_key
    },
    timeout=60
)

response.raise_for_status()
result = response.json()

#extracting the series from the response
results = result["Results"]["series"]

#column for each series
columns = []

for series in results:
    data = pd.DataFrame(series["data"])

    if data.empty:
        raise ValueError(f"No data returned for {series['seriesID']}")

    monthly_periods = [f"M{month:02d}" for month in range(1, 13)]
    data = data[data["period"].isin(monthly_periods)].copy()

    #Combine year and month into a date.
    data["date"] = pd.to_datetime(
        data["year"] + "-" + data["period"].str[1:] + "-01"
    )

    #making vals nums
    values = data["value"].str.replace(",", "", regex=False)
    values = values.replace({"-": None, "--": None, "(NA)": None})
    data["value"] = pd.to_numeric(values, errors="raise")

    column = data.set_index("date")["value"]
    column.name = series_dict[series["seriesID"]]
    columns.append(column)

# Cleaning the data
#combing the series
df = pd.concat(columns, axis=1).sort_index()
df.index.name = "date"

#identify missing observations without replacing them
print(df.isna().sum())

#check for duplicate months
print(df.index.duplicated().sum())

#sort observations from oldest to newest
df = df.sort_index()

#create a complete monthly calendar
#this leaves any missing months blank rather than skipping them
monthly_dates = pd.date_range(
    start=df.index.min(),
    end=df.index.max(),
    freq="MS"
)

df = df.reindex(monthly_dates)
df.index.name = "date"

#calculate monthly payroll job gains or losses
df["nonfarm_monthly_change"] = df["nonfarm_employment"].diff()

#calculate the monthly change in unemployment
#  the result is in percentage points
df["unemployment_change_pp"] = df["unemployment_rate"].diff()

#compare unemployment across different education groups
#positive values mean the high-school group's rate is higher
df["education_gap_pp"] = (
    df["unemployment_high_school"]
    - df["unemployment_bachelors"]
)

# some prelim charts

chart_data = df.reset_index()

#1 nonfarm employment overtime
employment_fig = px.line(
    chart_data,
    x = "date",
    y = "nonfarm_employment",
    title = "U.S. Nonfarm Employment",
    labels = {
        "date": "Month",
        "nonfarm_employment": "Jobs (thousands)",
    }
)
employment_fig.show()

employment_change_fig = px.bar(
    chart_data,
    x = "date",
    y = "nonfarm_monthly_change",
    title = "Monthly Change in Nonfarm Payroll Employment",
    labels = {
        "date": "Month",
        "nonfarm_monthly_change": "Job change (thousands)",
    }
)

employment_change_fig.show()



unemployment_fig = px.line(
   chart_data,
   x = "date",
   y = ["unemployment_rate", "u6_rate"],
   title = "Unemployment and People who are Underemployed",
   labels = {
    "date": "Month",
    "value": "Percent",
    "variable": "Measure"
   } 
)

# better names
line_names = {
    "unemployment_rate": "Unemployment rate",
    "u6_rate": "Underemployed rate"
}

for line in unemployment_fig.data:
    new_name = line_names[line.name]
    line.update(
        name=new_name,
        hovertemplate=(
            "Month: %{x|%B %Y}<br>"
            + new_name
            + ": %{y:.1f}%<extra></extra>"
        ),
        connectgaps=False
    )

## leaving the gaps from the BLS data 
unemployment_fig.update_traces(connectgaps=False)
unemployment_fig.show()

#employment across five industries
industry_columns = [
    "manufacturing",
    "construction",
    "leisure_hospitality",
    "health_care",
    "government"
]

# making a separate table with betters names
industry_data = chart_data[
    ["date"] + industry_columns
].rename(
    columns={
        "manufacturing": "Manufacturing",
        "construction": "Construction",
        "leisure_hospitality": "Leisure and hospitality",
        "health_care": "Healthcare",
        "government": "Government"
    }
)

#use names that actually exist in the renamed table
industry_names = industry_data.columns.drop("date").tolist()

industry_fig = px.line(
    industry_data,
    x="date",
    y=industry_names,
    title="Payroll Employment Across Industries",
    labels={
        "date": "Month",
        "value": "Payroll jobs (thousands)",
        "variable": "Industry"
    }
)

industry_fig.update_traces(connectgaps=False)
industry_fig.show()


## People working part time for economic reasons
part_time_fig = px.line(
    chart_data,
    x="date",
    y="part_time_economic",
    title="People Working Part Time for Economic Reasons",
    labels={
        "date": "Month",
        "part_time_economic": "People (thousands)"
    }
)

part_time_fig.update_traces(connectgaps=False)
part_time_fig.show()


##unemployment rates by education
education_data = chart_data[
    [
        "date",
        "unemployment_high_school",
        "unemployment_bachelors"
    ]
].rename(
    columns={
        "unemployment_high_school": "High school graduate, no college",
        "unemployment_bachelors": "Bachelor's degree or higher"
    }
)

education_names = education_data.columns.drop("date").tolist()

education_fig = px.line(
    education_data,
    x="date",
    y=education_names,
    title="Unemployment by Education",
    labels={
        "date": "Month",
        "value": "Unemployment rate (%)",
        "variable": "Education"
    }
)

education_fig.update_traces(connectgaps=False)
education_fig.show()

## saving things to csv
save_location = Path.home() / "Downloads" / "labor_data.csv"
df.to_csv(save_location, index=True, index_label="date")
