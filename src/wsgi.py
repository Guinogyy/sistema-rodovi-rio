import sys
import os

# Ensure the src directory is in the path
sys.path.insert(0, os.path.dirname(__file__))

from web import app
from database import initialize_db

# Initialize database schemas before starting the app
initialize_db()

if __name__ == "__main__":
    app.run()
