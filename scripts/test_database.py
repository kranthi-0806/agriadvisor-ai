
import sys
from pathlib import Path

from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.database import engine


try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user;")
        )

        database_name, username = result.fetchone()

        print("PostgreSQL connection successful!")
        print("Database:", database_name)
        print("Username:", username)

except Exception as error:
    print("Database connection failed!")
    print(error)
