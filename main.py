import pandas as pd
import csv
from datetime import datetime

df = pd.read_csv("data\input/claims_index.csv")

print(df)

##df["service_date"] = pd.to_datetime(df["service_date"], format="%Y-%m-%d")

