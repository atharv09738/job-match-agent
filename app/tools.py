import sqlite3
import json
import os
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone

from .models import Preference, Job, MatchResult, SearchFilters, SearchResults


DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "jobs.db")


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with tables if they don't exist."""
    conn = get_db()
    cursor = conn.cursor()

    # Create jobs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            skills TEXT,
            description TEXT
        )
    """)

    # Create user preferences table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            user_id TEXT PRIMARY KEY,
            must_haves TEXT,
            dealbreakers TEXT,
            locations TEXT,
            seniority TEXT,
            industries TEXT,
            updated_at TEXT
        )
    """)

    # Create conversation memory table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversation_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            role TEXT,
            content TEXT,
            timestamp TEXT,
            FOREIGN KEY (user_id) REFERENCES user_preferences(user_id)
        )
    """)

    conn.commit()
    conn.close()


def save_jobs(job_postings: List[Dict]):
    """Save a list of job postings to the database."""
    conn = get_db()
    cursor = conn.cursor()

    for job in job_postings:
        cursor.execute(
            """INSERT OR REPLACE INTO jobs (id, title, company, location, skills, description)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                job.get("id", ""),
                job.get("title", ""),
                job.get("company", ""),
                job.get("location", ""),
                json.dumps(job.get("skills", [])),
                job.get("description", "")
            )
        )

    conn.commit()
    conn.close()


def search_jobs(query: str = "", filters: Optional[Dict] = None) -> List[Dict]:
    """Search jobs with optional query and filters.

    Args:
        query: Search term to match against title/description
        filters: Dict with must_haves, dealbreakers, locations, seniority

    Returns:
        List of job dicts matching the criteria
    """
    conn = get_db()
    cursor = conn.cursor()

    # Base query
    sql = "SELECT id, title, company, location, skills, description FROM jobs WHERE 1=1"
    params = []

    # Apply query filter
    if query:
        sql += " AND (title LIKE ? OR description LIKE ?)"
        params.append(f"%{query}%")
        params.append(f"%{query}%")

    # Apply must_haves filter (jobs must have at least one of these skills)
    if filters and filters.get("must_haves"):
        for skill in filters["must_haves"]:
            sql += " AND skills LIKE ?"
            params.append(f"%{skill}%")

    # Apply dealbreakers filter (jobs must NOT have these skills)
    if filters and filters.get("dealbreakers"):
        for skill in filters["dealbreakers"]:
            sql += " AND skills NOT LIKE ?"
            params.append(f"%{skill}%")

    # Apply locations filter
    if filters and filters.get("locations"):
        for loc in filters["locations"]:
            sql += " AND location LIKE ?"
            params.append(f"%{loc}%")

    # Apply seniority filter
    if filters and filters.get("seniority"):
        sql += " AND description LIKE ?"
        params.append(f"%{filters['seniority']}%")

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    jobs = []
    for row in rows:
        jobs.append({
            "id": row["id"],
            "title": row["title"],
            "company": row["company"],
            "location": row["location"],
            "skills": json.loads(row["skills"]) if row["skills"] else [],
            "description": row["description"]
        })

    return jobs


def get_job(job_id: str) -> Optional[Dict]:
    """Get a specific job by ID.

    Args:
        job_id: The job's unique identifier

    Returns:
        Job dict or None if not found
    """
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, title, company, location, skills, description FROM jobs WHERE id = ?",
        (job_id,)
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return None

    return {
        "id": row["id"],
        "title": row["title"],
        "company": row["company"],
        "location": row["location"],
        "skills": json.loads(row["skills"]) if row["skills"] else [],
        "description": row["description"]
    }


def remember_preference(user_id: str, preference_type: str, value: str):
    """Store a user preference.

    Args:
        user_id: Unique user identifier
        preference_type: Type of preference (must_have, dealbreaker, location, seniority, industry)
        value: The preference value
    """
    conn = get_db()
    cursor = conn.cursor()

    # Get existing preferences
    cursor.execute(
        "SELECT must_haves, dealbreakers, locations, seniority, industries FROM user_preferences WHERE user_id = ?",
        (user_id,)
    )
    row = cursor.fetchone()

    if row:
        # Parse existing preferences
        preferences = {}
        for i, key in enumerate(["must_haves", "dealbreakers", "locations", "seniority", "industries"]):
            val = row[i]
            if val:
                preferences[key] = json.loads(val)
            else:
                preferences[key] = []

        # Add new value
        if preference_type in preferences:
            if value not in preferences[preference_type]:
                preferences[preference_type].append(value)
        else:
            preferences[preference_type] = [value]

        # Convert back to JSON
        updated = {}
        for key, vals in preferences.items():
            updated[key] = vals

        updated["updated_at"] = datetime.now(timezone.utc).isoformat()

        # Update database
        cursor.execute(
            """UPDATE user_preferences
               SET must_haves = ?, dealbreakers = ?, locations = ?, seniority = ?, industries = ?, updated_at = ?
               WHERE user_id = ?""",
            (
                json.dumps(updated.get("must_haves", [])),
                json.dumps(updated.get("dealbreakers", [])),
                json.dumps(updated.get("locations", [])),
                updated.get("seniority", ""),
                json.dumps(updated.get("industries", [])),
                updated.get("updated_at", ""),
                user_id
            )
        )
    else:
        # Create new preferences
        preferences = {
            "must_haves": [value] if preference_type == "must_have" else [],
            "dealbreakers": [value] if preference_type == "dealbreaker" else [],
            "locations": [value] if preference_type == "location" else [],
            "seniority": value if preference_type == "seniority" else "",
            "industries": [value] if preference_type == "industry" else []
        }
        preferences["updated_at"] = datetime.now(timezone.utc).isoformat()

        cursor.execute(
            """INSERT INTO user_preferences (user_id, must_haves, dealbreakers, locations, seniority, industries, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                json.dumps(preferences.get("must_haves", [])),
                json.dumps(preferences.get("dealbreakers", [])),
                json.dumps(preferences.get("locations", [])),
                preferences.get("seniority", ""),
                json.dumps(preferences.get("industries", [])),
                preferences.get("updated_at", "")
            )
        )

    conn.commit()
    conn.close()


def get_user_preferences(user_id: str) -> Dict:
    """Get all user preferences.

    Args:
        user_id: Unique user identifier

    Returns:
        Dict with preference categories
    """
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT must_haves, dealbreakers, locations, seniority, industries FROM user_preferences WHERE user_id = ?",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return {
            "must_haves": [],
            "dealbreakers": [],
            "locations": [],
            "seniority": None,
            "industries": []
        }

    preferences = {}
    for i, key in enumerate(["must_haves", "dealbreakers", "locations", "seniority", "industries"]):
        val = row[i]
        if val:
            preferences[key] = json.loads(val)
        else:
            preferences[key] = []

    return preferences


def remember_conversation(user_id: str, role: str, content: str):
    """Store a conversation turn in memory.

    Args:
        user_id: Unique user identifier
        role: 'user' or 'assistant'
        content: The message content
    """
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """INSERT INTO conversation_memory (user_id, role, content, timestamp)
           VALUES (?, ?, ?, ?)""",
        (user_id, role, content, datetime.now(timezone.utc).isoformat())
    )

    conn.commit()
    conn.close()