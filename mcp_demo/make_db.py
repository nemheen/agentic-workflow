import random, sqlite3

random.seed(42)

conn = sqlite3.connect("features.db")
conn.execute("DROP TABLE IF EXISTS user_features")
conn.execute("""CREATE TABLE user_features (
	user_id INTEGER PRIMARY KEY, country TEXT, age INTEGER, sessions_7d INTEGER,
	avg_order_value REAL, days_since_last_order INTEGER, churn_risk REAL)""")

rows = []
for uid in range(1, 201):
	sessions, days = random.randint(0, 30), random.randint(0, 120)
	churn = max(0.0, round(min(1.0, days/120 + (0.3 if sessions < 3 else 0) - sessions/100), 2))
	rows.append((uid, random.choice(["MN", "US", "DE", "JP", "KR"]), random.randint(18, 70),
		sessions, round(random.uniform(5, 250), 2), days, churn))

conn.executemany("INSERT INTO user_features VALUES (?,?,?,?,?,?,?)", rows)

try: 
	conn.commit()
	print("Database 'features.db' created with table 'user_features' and 200 rows of sample data.")
except Exception as e:
	print(f"Error committing to database: {e}")
