import pandas as pd
import mysql.connector

# DB Connection
conn = mysql.connector.connect(
    host="gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
    user="XUJGC49N33rExVm.root",
    password="vBOQshblMDIG0E8u",
    database="Nutrition_db",
    port=4000
)

print("✅ Database connected successfully")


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