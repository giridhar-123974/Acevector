#!/usr/bin/env python3
"""Start the complete PeopleFlow full-stack app. No installs needed.
Usage: python3 run.py [--reset]   then open http://localhost:8000
"""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent / "backend"))
if "--reset" in sys.argv:
    db = pathlib.Path(os.environ.get("PEOPLEFLOW_DB", pathlib.Path(__file__).parent / "peopleflow.db"))
    if db.exists():
        db.unlink()
        print("Database reset.")
from app.server import main
if __name__ == "__main__":
    main()
