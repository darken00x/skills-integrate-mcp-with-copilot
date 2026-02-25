"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os
from pathlib import Path
import sqlite3
from typing import Dict, Any

DB_PATH = Path(__file__).parent / "activities.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    # create tables if they don't exist
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS activities (
            name TEXT PRIMARY KEY,
            description TEXT,
            schedule TEXT,
            max_participants INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS participants (
            activity_name TEXT,
            email TEXT,
            PRIMARY KEY (activity_name, email),
            FOREIGN KEY (activity_name) REFERENCES activities(name)
        )
        """
    )
    # seed with initial data if empty
    cur = conn.execute("SELECT COUNT(*) AS cnt FROM activities")
    row = cur.fetchone()
    if row and row["cnt"] == 0:
        for name, info in initial_activities.items():
            conn.execute(
                "INSERT INTO activities (name, description, schedule, max_participants) VALUES (?, ?, ?, ?)",
                (name, info["description"], info["schedule"], info["max_participants"]),
            )
            for email in info.get("participants", []):
                conn.execute(
                    "INSERT INTO participants (activity_name, email) VALUES (?, ?)",
                    (name, email),
                )
    conn.commit()
    conn.close()
app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")


@app.on_event("startup")
def startup_event():
    # ensure database is initialized when the app starts
    init_db()

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# initial activity data used to populate the database on first run
initial_activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


def fetch_activities() -> Dict[str, Any]:
    """Return all activities from the database with their participants."""
    conn = get_db()
    activities: Dict[str, Any] = {}
    cur = conn.execute("SELECT name, description, schedule, max_participants FROM activities")
    for row in cur.fetchall():
        name = row["name"]
        pcur = conn.execute(
            "SELECT email FROM participants WHERE activity_name = ?", (name,)
        )
        participants = [r["email"] for r in pcur.fetchall()]
        activities[name] = {
            "description": row["description"],
            "schedule": row["schedule"],
            "max_participants": row["max_participants"],
            "participants": participants,
        }
    conn.close()
    return activities


@app.get("/activities")
def get_activities():
    return fetch_activities()


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    conn = get_db()
    # ensure activity exists and fetch max participants
    cur = conn.execute(
        "SELECT max_participants FROM activities WHERE name = ?", (activity_name,)
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    # check if already signed up
    pcur = conn.execute(
        "SELECT 1 FROM participants WHERE activity_name = ? AND email = ?",
        (activity_name, email),
    )
    if pcur.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Student is already signed up")

    conn.execute(
        "INSERT INTO participants (activity_name, email) VALUES (?, ?)" ,
        (activity_name, email),
    )
    conn.commit()
    conn.close()
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    conn = get_db()
    # validate activity exists
    cur = conn.execute(
        "SELECT 1 FROM activities WHERE name = ?", (activity_name,)
    )
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    # ensure student is registered
    pcur = conn.execute(
        "SELECT 1 FROM participants WHERE activity_name = ? AND email = ?",
        (activity_name, email),
    )
    if not pcur.fetchone():
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity",
        )

    conn.execute(
        "DELETE FROM participants WHERE activity_name = ? AND email = ?",
        (activity_name, email),
    )
    conn.commit()
    conn.close()
    return {"message": f"Unregistered {email} from {activity_name}"}
