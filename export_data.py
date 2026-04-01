import pandas as pd
from sqlalchemy import create_engine
import urllib

# 1. Kết nối SQL Server
SERVER_NAME = 'DESKTOP-MSMDJT3\\MSSQLSERVER1'
DATABASE_NAME = 'DW_Assignment'
conn_str = f"DRIVER={{SQL Server}};SERVER={SERVER_NAME};DATABASE={DATABASE_NAME};Trusted_Connection=yes;"
quoted_conn_str = urllib.parse.quote_plus(conn_str)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={quoted_conn_str}")

# 2. Định nghĩa các câu truy vấn
query_ccu = """
    SELECT t.Year, SUM(f.Peak_CCU) AS Total_Peak_CCU
    FROM Fact_Market_Reception f
    JOIN Dim_Time t ON f.DateKey = t.DateKey
    WHERE t.Year IS NOT NULL AND t.Year >= 2000
    GROUP BY t.Year
    ORDER BY t.Year
"""

query_platform = """
    SELECT t.Year,
        SUM(CAST(g.Windows AS INT)) as Windows_Support,
        SUM(CAST(g.Mac AS INT)) as Mac_Support,
        SUM(CAST(g.Linux AS INT)) as Linux_Support
    FROM Dim_Game_Profile g
    JOIN Fact_Market_Reception f ON g.AppID = f.AppID
    JOIN Dim_Time t ON f.DateKey = t.DateKey
    WHERE t.Year IS NOT NULL AND t.Year >= 2010
    GROUP BY t.Year
    ORDER BY t.Year
"""

# 3. Xuất ra file CSV
print("Đang truy xuất và xuất dữ liệu...")
pd.read_sql(query_ccu, engine).to_csv('ccu_data.csv', index=False)
pd.read_sql(query_platform, engine).to_csv('platform_data.csv', index=False)
print("Thành công! Đã tạo file ccu_data.csv và platform_data.csv")