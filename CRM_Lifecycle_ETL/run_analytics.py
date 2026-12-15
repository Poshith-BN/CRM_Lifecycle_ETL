import sqlite3
from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parent
with sqlite3.connect(root/'outputs/crm.db') as conn:
    queries = (root/'sql/analytics.sql').read_text().split(';')
    for i, query in enumerate(queries, 1):
        if 'SELECT' in query:
            result = pd.read_sql_query(query, conn)
            print(f'\nQuestion {i}\n', result.to_string(index=False))
            result.to_csv(root/'outputs'/f'analytics_{i}.csv', index=False)
