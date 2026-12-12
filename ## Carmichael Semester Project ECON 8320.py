## Carmichael Semester Project ECON 8320- Tools for data science

## part 1 getting the data 

#importing everything
import requests
import pandas as pd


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

#combing the series
df = pd.concat(columns, axis=1).sort_index()
df.index.name = "date"

df.tail()