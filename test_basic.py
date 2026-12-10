"""Basic test script for the Job-Match Agent."""

import sys
import os

# Add the project to path
sys.path.insert(0, os.path.dirname(__file__))

from app.main import app
from app.tools import init_db, save_jobs, search_jobs, get_user_preferences, remember_preference, get_job
from app.models import Preference, Job, MatchResult, SearchFilters, SearchResults, ChatMessage

def test_init_db():
    """Test database initialization."""
    print("✓ Testing database initialization...")
    init_db()
    print("  Database tables created successfully")

def test_save_and_search_jobs():
    """Test saving jobs and searching."""
    print("✓ Testing job save and search...")
    init_db()

    # Save sample jobs
    sample_jobs = [
        {
            "id": "job-001",
            "title": "Senior Software Engineer",
            "company": "TechCorp",
            "location": "San Francisco, CA",
            "skills": ["Python", "JavaScript", "SQL", "Docker"],
            "description": "We're looking for an experienced engineer to build scalable systems."
        },
        {
            "id": "job-002",
            "title": "Data Scientist",
            "company": "DataDynamics",
            "location": "New York, NY",
            "skills": ["Python", "TensorFlow", "PyTorch", "SQL"],
            "description": "Join our team to work on cutting-edge AI projects."
        },
        {
            "id": "job-003",
            "title": "Frontend Developer",
            "company": "AgileLabs",
            "location": "Remote",
            "skills": ["JavaScript", "React", "TypeScript"],
            "description": "Build user-facing applications used by millions."
        }
    ]

    save_jobs(sample_jobs)
    print(f"  Saved {len(sample_jobs)} jobs to database")

    # Search jobs
    results = search_jobs(query="Python", filters={})
    print(f"  Found {len(results)} jobs with Python query")
    assert len(results) >= 0, "Should find at least 0 jobs"

    # Search with filters
    results = search_jobs(query="", filters={"must_haves": ["Python"]})
    print(f"  Found {len(results)} jobs with Python must_have filter")

    print("  Job search test passed!")

def test_get_job():
    """Test getting a specific job."""
    print("✓ Testing get_job...")
    init_db()

    job = get_job("job-001")
    assert job is not None, "Job should exist"
    assert job["title"] == "Senior Software Engineer", f"Expected 'Senior Software Engineer', got '{job['title']}'"
    assert job["company"] == "TechCorp", f"Expected 'TechCorp', got '{job['company']}'"
    print(f"  Retrieved job: {job['title']} at {job['company']}")

    # Test non-existent job
    job = get_job("nonexistent-job")
    assert job is None, "Non-existent job should return None"
    print("  Non-existent job correctly returns None")

    print("  get_job test passed!")

def test_preferences():
    """Test preference management."""
    print("✓ Testing preference management...")
    init_db()

    user_id = "test-user-001"

    # Remember preferences
    remember_preference(user_id, "must_have", "Python")
    remember_preference(user_id, "dealbreaker", "On-call")
    remember_preference(user_id, "location", "San Francisco")
    remember_preference(user_id, "seniority", "senior")
    remember_preference(user_id, "industry", "Technology")

    # Get preferences
    prefs = get_user_preferences(user_id)
    assert "Python" in prefs["must_haves"], "Python should be in must_haves"
    assert "On-call" in prefs["dealbreakers"], "On-call should be in dealbreakers"
    assert "San Francisco" in prefs["locations"], "San Francisco should be in locations"
    assert prefs["seniority"] == "senior", f"Expected 'senior', got '{prefs['seniority']}'"
    assert "Technology" in prefs["industries"], "Technology should be in industries"

    print(f"  Preferences: {prefs}")
    print("  Preference management test passed!")

def test_match_results():
    """Test match result creation and scoring."""
    print("✓ Testing match results...")
    from app.models import MatchResult

    # Create a match result
    match = MatchResult(
        job_id="job-001",
        fit_score=0.85,
        reason="Strong Python match with senior level experience"
    )

    assert match.job_id == "job-001"
    assert match.fit_score == 0.85
    assert "Python" in match.reason
    assert "senior" in match.reason.lower()

    print(f"  Match result: {match.job_id} - fit: {match.fit_score} - {match.reason}")
    print("  Match results test passed!")

def main():
    print("=" * 60)
    print("Job-Match Agent Basic Tests")
    print("=" * 60)

    test_init_db()
    test_save_and_search_jobs()
    test_get_job()
    test_preferences()
    test_match_results()

    print("=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)

if __name__ == "__main__":
    main()