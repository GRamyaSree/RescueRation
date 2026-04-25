import mysql.connector

mysql_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'ramya@2004',
    'database': 'foodbridge_db'
}

try:
    print("Trying to connect to MySQL...")
    conn = mysql.connector.connect(**mysql_config)
    print("✅ Connected to MySQL")
    conn.close()  # Make sure to close the connection once you're done
except mysql.connector.Error as err:
    print(f"❌ MySQL connection error: {err}")
