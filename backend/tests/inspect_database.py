from backend.app.core.database import get_connection

connection = get_connection()

print("Database connected successfully!")

tables = connection.execute(
    """
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    """
).fetchall()

print("\nAvailable tables:")

for table in tables:
    print(table["name"])

connection.close()