import sqlite3
import pandas as pd

df = pd.read_csv("swiftdrop_clean_orders.csv")
conn = sqlite3.connect("swiftdrop.db")
df.to_sql("swiftdrop_clean_orders", conn, if_exists="replace", index=False)

with open("analysis_queries.sql", "r", encoding="utf-8") as f:
    sql_script = f.read()

# Split queries by semicolon and run each one
queries = [q.strip() for q in sql_script.split(";") if q.strip()]
for idx, query in enumerate(queries, start=1):
    print(f"\n--- Query {idx} Result ---")
    res_df = pd.read_sql_query(query, conn)
    print(res_df.to_string(index=False))

conn.close()