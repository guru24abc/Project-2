# # =========================================================
# # ------ STEP 0: IMPORT LIBRARIES & INSTALL CHECK ------
# # =========================================================
# !pip install pycountry
import pandas as pd
import requests
import sqlite3
import pycountry
import seaborn as sns
import matplotlib.pyplot as plt

plt.style.use("default")

# =========================================================
# ------ STEP 1: DATA COLLECTION FROM WHO API ------
# =========================================================

urls = {
    "obesity_adult": "https://ghoapi.azureedge.net/api/NCD_BMI_30C",
    "obesity_child": "https://ghoapi.azureedge.net/api/NCD_BMI_PLUS2C",
    "malnutrition_adult": "https://ghoapi.azureedge.net/api/NCD_BMI_18C",
    "malnutrition_child": "https://ghoapi.azureedge.net/api/NCD_BMI_MINUS2C"
}

def load_data(url):
    r = requests.get(url, timeout=30)

    if r.status_code != 200:
        raise Exception(f"API failed with status code {r.status_code}")

    try:
        data = r.json()
    except ValueError:
        raise Exception("Response is NOT JSON. API may be down.")

    if "value" not in data:
        raise Exception("JSON format changed or empty response")

    return pd.DataFrame(data["value"])


df_ob_adult = load_data(urls["obesity_adult"])
df_ob_child = load_data(urls["obesity_child"])
df_mal_adult = load_data(urls["malnutrition_adult"])
df_mal_child = load_data(urls["malnutrition_child"])

# Add age group
df_ob_adult["age_group"] = "Adult"
df_ob_child["age_group"] = "Child/Adolescent"
df_mal_adult["age_group"] = "Adult"
df_mal_child["age_group"] = "Child/Adolescent"

# Combine
df_obesity = pd.concat([df_ob_adult, df_ob_child], ignore_index=True)
df_malnutrition = pd.concat([df_mal_adult, df_mal_child], ignore_index=True)

# Filter years
df_obesity = df_obesity[df_obesity["TimeDim"].between(2012, 2022)]
df_malnutrition = df_malnutrition[df_malnutrition["TimeDim"].between(2012, 2022)]


# =========================================================
# ------ STEP 2: DATA CLEANING & FEATURE ENGINEERING ------
# =========================================================

cols = [
    "ParentLocation", "Dim1", "TimeDim", "Low", "High",
    "NumericValue", "SpatialDim", "age_group"
]

df_obesity = df_obesity[cols]
df_malnutrition = df_malnutrition[cols]

rename_map = {
    "ParentLocation": "Region",
    "Dim1": "Gender",
    "TimeDim": "Year",
    "NumericValue": "Mean_Estimate",
    "Low": "LowerBound",
    "High": "UpperBound",
    "SpatialDim": "Country"
}

df_obesity.rename(columns=rename_map, inplace=True)
df_malnutrition.rename(columns=rename_map, inplace=True)

gender_map = {
    "SEX_MLE": "Male",
    "SEX_FMLE": "Female",
    "SEX_BTSX": "Both"
}

df_obesity["Gender"] = df_obesity["Gender"].map(gender_map)
df_malnutrition["Gender"] = df_malnutrition["Gender"].map(gender_map)

special_cases = {
    'GLOBAL': 'Global',
    'WB_LMI': 'Low & Middle Income',
    'AFR': 'Africa',
    'EUR': 'Europe',
    'SEAR': 'South-East Asia',
    'WPR': 'Western Pacific',
    'AMR': 'Americas',
    'WB_HI': 'High Income',
    'WB_LI': 'Low Income',
    'WB_UMI': 'Low & Middle Income',

}

def convert_country(code):
    try:
        return pycountry.countries.get(alpha_3=code).name
    except:
        return special_cases.get(code, code)

df_obesity["Country"] = df_obesity["Country"].apply(convert_country)
df_malnutrition["Country"] = df_malnutrition["Country"].apply(convert_country)

df_obesity["CI_Width"] = df_obesity["UpperBound"] - df_obesity["LowerBound"]
df_malnutrition["CI_Width"] = df_malnutrition["UpperBound"] - df_malnutrition["LowerBound"]

def obesity_level(x):
    if x >= 30:
        return "High"
    elif x >= 25:
        return "Moderate"
    else:
        return "Low"

def malnutrition_level(x):
    if x >= 20:
        return "High"
    elif x >= 10:
        return "Moderate"
    else:
        return "Low"

df_obesity["Obesity_Level"] = df_obesity["Mean_Estimate"].apply(obesity_level)
df_malnutrition["Malnutrition_Level"] = df_malnutrition["Mean_Estimate"].apply(malnutrition_level)

# # =========================================================
# ------ STEP 3: EDA & VISUALIZATION (SEABORN) ------
# =========================================================

plt.figure(figsize=(6,4))
sns.histplot(df_obesity["Mean_Estimate"], bins=30)
plt.title("Obesity Distribution")
plt.show()

plt.figure(figsize=(6,4))
sns.lineplot(data=df_obesity, x="Year", y="Mean_Estimate", estimator="mean")
plt.title("Global Obesity Trend")
plt.show()

plt.figure(figsize=(8,4))
sns.boxplot(data=df_obesity, x="Region", y="Mean_Estimate")
plt.xticks(rotation=90)
plt.title("Region-wise Obesity")
plt.show()

plt.figure(figsize=(6,4))
sns.barplot(data=df_obesity, x="Gender", y="Mean_Estimate")
plt.title("Obesity by Gender")
plt.show()

plt.figure(figsize=(6,4))
sns.scatterplot(data=df_obesity, x="Mean_Estimate", y="CI_Width")
plt.title("CI Width vs Obesity")
plt.show()



# # ============================================
# # STEP 4: SQLITE DB CREATION & DATA INSERTION
# # ============================================


import mysql.connector

# MySQL connection (TiDB / local MySQL)
conn = mysql.connector.connect(
    host="gateway01.ap-southeast-1.prod.aws.tidbcloud.com",     
    user="XUJGC49N33rExVm.root",
    password="vBOQshblMDIG0E8u",
    database="Nutrition_db",
    port=4000                
) 

cursor = conn.cursor()

# Drop tables if exist
cursor.execute("DROP TABLE IF EXISTS obesity")
cursor.execute("DROP TABLE IF EXISTS malnutrition")

# Create OBESITY table
cursor.execute("""
CREATE TABLE obesity (
    Year INT,
    Gender VARCHAR(20),
    Mean_Estimate FLOAT,
    LowerBound FLOAT,
    UpperBound FLOAT,
    Age_Group VARCHAR(50),
    Country VARCHAR(100),
    Region VARCHAR(100),
    CI_Width FLOAT,
    Obesity_Level VARCHAR(50)
)
""")

# Create MALNUTRITION table
cursor.execute("""
CREATE TABLE malnutrition (
    Year INT,
    Gender VARCHAR(20),
    Mean_Estimate FLOAT,
    LowerBound FLOAT,
    UpperBound FLOAT,
    Age_Group VARCHAR(50),
    Country VARCHAR(100),
    Region VARCHAR(100),
    CI_Width FLOAT,
    Malnutrition_Level VARCHAR(50)
)
""")

conn.commit()


# Insert obesity data
insert_obesity = """
INSERT INTO obesity
(Year, Gender, Mean_Estimate, LowerBound, UpperBound,
 Age_Group, Country, Region, CI_Width, Obesity_Level)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""

obesity_data = [
    (
        int(row["Year"]),
        row["Gender"],
        float(row["Mean_Estimate"]),
        float(row["LowerBound"]),
        float(row["UpperBound"]),
        row["age_group"],
        row["Country"],
        row["Region"],
        float(row["CI_Width"]),
        row["Obesity_Level"]
    )
    for _, row in df_obesity.iterrows()
]

cursor.executemany(insert_obesity, obesity_data)
conn.commit()
print("✅ Obesity data inserted FAST")



# Insert malnutrition data
insert_malnutrition = """
INSERT INTO malnutrition
(Year, Gender, Mean_Estimate, LowerBound, UpperBound,
 Age_Group, Country, Region, CI_Width, Malnutrition_Level)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""

malnutrition_data = [
    (
        int(row["Year"]),
        row["Gender"],
        float(row["Mean_Estimate"]),
        float(row["LowerBound"]),
        float(row["UpperBound"]),
        row["age_group"],
        row["Country"],
        row["Region"],
        float(row["CI_Width"]),
        row["Malnutrition_Level"]
    )
    for _, row in df_malnutrition.iterrows()
]

cursor.executemany(insert_malnutrition, malnutrition_data)
conn.commit()
print("✅ Malnutrition data inserted FAST")



# # ============================================
#STEP 5: ALL 25 SQL QUERIES
# ============================================

queries = {

# -------- OBESITY (10) --------

"Q1_Top_Regions_Obesity_2022": """
SELECT Region, AVG(Mean_Estimate) avg_obesity
FROM obesity
WHERE Year = 2022
GROUP BY Region
ORDER BY avg_obesity DESC
LIMIT 5;
""",

"Q2_Top_Countries_Obesity": """
SELECT Country, AVG(Mean_Estimate) avg_obesity
FROM obesity
GROUP BY Country
ORDER BY avg_obesity DESC
LIMIT 5;
""",

"Q3_India_Obesity_Trend": """
SELECT Year, AVG(Mean_Estimate)
FROM obesity
WHERE Country='India'
GROUP BY Year
ORDER BY Year;
""",

"Q4_Avg_Obesity_Gender": """
SELECT Gender, AVG(Mean_Estimate)
FROM obesity
GROUP BY Gender;
""",

"Q5_Country_Count_Level_Age": """
SELECT Obesity_Level, Age_Group, COUNT(DISTINCT Country)
FROM obesity
GROUP BY Obesity_Level, Age_Group;
""",

"Q6_Least_Reliable_Countries": """
SELECT Country, AVG(CI_Width) avg_ci
FROM obesity
GROUP BY Country
ORDER BY avg_ci DESC
LIMIT 5;
""",

"Q7_Avg_Obesity_Age": """
SELECT Age_Group, AVG(Mean_Estimate)
FROM obesity
GROUP BY Age_Group;
""",

"Q8_Low_Consistent_Countries": """
SELECT Country, AVG(Mean_Estimate) avg_ob, AVG(CI_Width) avg_ci
FROM obesity
GROUP BY Country
HAVING avg_ob < 25 AND avg_ci < 3
LIMIT 10;
""",

"Q9_Female_Male_Gap": """
SELECT o1.Country, o1.Year,
(o1.Mean_Estimate - o2.Mean_Estimate) diff
FROM obesity o1
JOIN obesity o2
ON o1.Country=o2.Country AND o1.Year=o2.Year
WHERE o1.Gender='Female' AND o2.Gender='Male'
ORDER BY diff DESC;
""",

"Q10_Global_Obesity_Trend": """
SELECT Year, AVG(Mean_Estimate)
FROM obesity
GROUP BY Year
ORDER BY Year;
""",

# -------- MALNUTRITION (10) --------

"Q11_Avg_Malnutrition_Age": """
SELECT Age_Group, AVG(Mean_Estimate)
FROM malnutrition
GROUP BY Age_Group;
""",

"Q12_Top_Countries_Malnutrition": """
SELECT Country, AVG(Mean_Estimate)
FROM malnutrition
GROUP BY Country
ORDER BY AVG(Mean_Estimate) DESC
LIMIT 5;
""",

"Q13_Africa_Malnutrition_Trend": """
SELECT Year, AVG(Mean_Estimate)
FROM malnutrition
WHERE Region='Africa'
GROUP BY Year;
""",

"Q14_Malnutrition_Gender": """
SELECT Gender, AVG(Mean_Estimate)
FROM malnutrition
GROUP BY Gender;
""",

"Q15_CIWidth_By_Age": """
SELECT Age_Group, AVG(CI_Width)
FROM malnutrition
GROUP BY Age_Group;
""",

"Q16_India_Nigeria_Brazil": """
SELECT Country, Year, AVG(Mean_Estimate)
FROM malnutrition
WHERE Country IN ('India','Nigeria','Brazil')
GROUP BY Country, Year;
""",

"Q17_Lowest_Malnutrition_Regions": """
SELECT Region, AVG(Mean_Estimate)
FROM malnutrition
GROUP BY Region
ORDER BY AVG(Mean_Estimate)
LIMIT 5;
""",

"Q18_Increasing_Malnutrition": """
SELECT Country,
MAX(Mean_Estimate) - MIN(Mean_Estimate) diff
FROM malnutrition
GROUP BY Country
HAVING diff > 0;
""",

"Q19_Min_Max_By_Year": """
SELECT Year, MIN(Mean_Estimate), MAX(Mean_Estimate)
FROM malnutrition
GROUP BY Year;
""",

"Q20_High_CIWidth_Flags": """
SELECT Country, Year, CI_Width
FROM malnutrition
WHERE CI_Width > 5;
""",

# -------- COMBINED (5) --------

"Q21_Obesity_vs_Malnutrition": """
SELECT o.Country,
AVG(o.Mean_Estimate) obesity,
AVG(m.Mean_Estimate) malnutrition
FROM obesity o
JOIN malnutrition m
ON o.Country=m.Country
GROUP BY o.Country
LIMIT 5;
""",

"Q22_Gender_Comparison": """
SELECT o.Gender,
       AVG(o.Mean_Estimate) AS obesity_avg,
       AVG(m.Mean_Estimate) AS malnutrition_avg
FROM obesity o
JOIN malnutrition m
ON o.Gender = m.Gender
GROUP BY o.Gender;
""",

"Q23_Africa_Americas": """
SELECT o.Region,
AVG(o.Mean_Estimate) obesity,
AVG(m.Mean_Estimate) malnutrition
FROM obesity o
JOIN malnutrition m
ON o.Region=m.Region
WHERE o.Region IN ('Africa','Americas')
GROUP BY o.Region;
""",

"Q24_Obesity_Higher": """
SELECT o.Country
FROM obesity o
JOIN malnutrition m
ON o.Country=m.Country
GROUP BY o.Country
HAVING AVG(o.Mean_Estimate) > AVG(m.Mean_Estimate);
""",

"Q25_Agewise_Trend": """
SELECT o.Age_Group, o.Year,
AVG(o.Mean_Estimate) obesity,
AVG(m.Mean_Estimate) malnutrition
FROM obesity o
JOIN malnutrition m
ON o.Year=m.Year AND o.Age_Group=m.Age_Group
GROUP BY o.Age_Group, o.Year;
"""
}

for name, query in queries.items():
    print(f"\n{name}")
    print(pd.read_sql(query, conn))

conn.close()
#print("\n✅ STEP 5 DONE: All 25 SQL queries executed")



# # =========================================================
# # ------ STEP 6: EXPORT CSV FOR POWER BI ------
# # =========================================================

# # df_obesity.to_csv("obesity.csv", index=False)
# # df_malnutrition.to_csv("malnutrition.csv", index=False)

# # print("CSV FILES EXPORTED FOR POWER BI")

# # conn.close()


