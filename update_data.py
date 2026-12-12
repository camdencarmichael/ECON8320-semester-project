## Updating the dataset with Github actionss 

#Updating data overtime
##importing stuff
import os
from pathlib import Path
from io import StringIO
import requests
import pandas as pd

#files stored beside this script
folder = Path(__file__).resolve().parent
data_file = folder / "labor_data.csv"
release_file = folder / "last_release.txt"

#GitHub will have the API key
api_key = os.environ["BLS_API_KEY"]

#same variables as Part 1
series_dict = {
    "CES0000000001": "nonfarm_employment",
    "LNS14000000": "unemployment_rate",
    "LNS13327709": "u6_rate",
    "LNS12032194": "part_time_economic",
    "LNS14027660": "unemployment_high_school",
    "LNS14027662": "unemployment_bachelors",
    "CES3000000001": "manufacturing",
    "CES2000000001": "construction",
    "CES7000000001": "leisure_hospitality",
    "CES6562000101": "health_care",
    "CES9000000001": "government"
}

#checking the official release calendar
calendar_url = "https://www.bls.gov/schedule/news_release/empsit.htm"

response = requests.get(calendar_url, timeout=60)
response.raise_for_status()

#read the release table into a DataFrame
calendar = pd.read_html(
    StringIO(response.text),
    attrs={"class": "release-list"}
)[0]

#combine the release date and time
calendar["release"] = pd.to_datetime(
    calendar["Release Date"] + " " + calendar["Release Time"],
    format="mixed"
).dt.tz_localize("America/New_York")

now = pd.Timestamp.now(tz="America/New_York")

#stop if the calendar needs attention
if calendar.empty or calendar["release"].max() <= now:
    raise ValueError("The release calendar needs checking.")

#find the latest release that has already occurred
released = calendar[calendar["release"] <= now].sort_values("release")

if released.empty:
    print("No release is due yet.")
    raise SystemExit()

latest_release = released.iloc[-1]
release_id = latest_release["release"].isoformat()

#stop if already collected this release
if release_file.exists() and data_file.exists():
    if release_file.read_text().strip() == release_id:
        print("This release has already been collected.")
        raise SystemExit()

#request recent years to include new months and revised values
url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

response = requests.post(
    url,
    json={
        "seriesid": list(series_dict.keys()),
        "startyear": str(now.year - 2),
        "endyear": str(now.year),
        "registrationkey": api_key
    },
    timeout=60
)

response.raise_for_status()
result = response.json()

if result.get("status") != "REQUEST_SUCCEEDED" or result.get("message"):
    raise ValueError(f"BLS request problem: {result.get('message')}")

results = result["Results"]["series"]

if {series["seriesID"] for series in results} != set(series_dict):
    raise ValueError("BLS did not return all requested series.")


columns = []

for series in results:
    data = pd.DataFrame(series["data"])

    if data.empty:
        raise ValueError(f"No data returned for {series['seriesID']}")

    monthly_periods = [f"M{month:02d}" for month in range(1, 13)]
    data = data[data["period"].isin(monthly_periods)].copy()

    data["date"] = pd.to_datetime(
        data["year"] + "-" + data["period"].str[1:] + "-01"
    )

    if data["date"].duplicated().any():
        raise ValueError("Duplicate months returned by BLS.")

    values = data["value"].str.replace(",", "", regex=False)
    values = values.replace({"-": None, "--": None, "(NA)": None})
    data["value"] = pd.to_numeric(values, errors="raise")

    column = data.set_index("date")["value"]
    column.name = series_dict[series["seriesID"]]
    columns.append(column)

new_data = pd.concat(columns, axis=1).sort_index()
new_data.index.name = "date"

#check that the expected new month is actually available
expected_month = pd.to_datetime(
    latest_release["Reference Month"],
    format="%B %Y"
)

if expected_month not in new_data.index:
    raise ValueError("The new month is not available yet. Try again later.")

if new_data.loc[expected_month].isna().any():
    raise ValueError("Some new values are unavailable. Try again later.")

#read the existing history, if we have already saved it
if data_file.exists():
    old_data = pd.read_csv(
        data_file,
        index_col="date",
        parse_dates=["date"]
    )

    #put the existing history and incoming data together
    updated_data = pd.concat([old_data, new_data])

    #keep the newest version when a month appears twice
    updated_data = updated_data[
        ~updated_data.index.duplicated(keep="last")
    ]

    updated_data = updated_data.sort_index()

else:
    #first collection creates the historical dataset
    updated_data = new_data

#save only after the checks have passed
temporary_file = folder / "labor_data.tmp"
updated_data.to_csv(temporary_file, index_label="date")
temporary_file.replace(data_file)

#record this release only after saving successfully
release_file.write_text(release_id)

updated_data = pd.concat([old_data, new_data])

updated_data = updated_data[
    ~updated_data.index.duplicated(keep="last")
]
