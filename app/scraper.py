"""Job scraper for populating the local dataset."""

import json
import random
from typing import List, Dict


# Sample job data - in production, this would be scraped from real job boards
SAMPLE_JOBS = [
    {
        "id": f"job-{i:04d}",
        "title": random.choice([
            "Software Engineer", "Senior Software Engineer", "Lead Software Engineer",
            "Frontend Developer", "Backend Developer", "Full Stack Developer",
            "Data Scientist", "Machine Learning Engineer", "DevOps Engineer",
            "Product Manager", "Technical Program Manager", "Site Reliability Engineer"
        ]),
        "company": random.choice([
            "TechCorp", "InnovateX", "DataDynamics", "CloudScale", "AgileLabs",
            "ProductFlow", "DevMaster", "QuantSystems", "AIWorks", "FullStack Inc"
        ]),
        "location": random.choice([
            "San Francisco, CA", "New York, NY", "Seattle, WA", "Austin, TX",
            "Remote", "Boston, MA", "Los Angeles, CA", "Chicago, IL",
            "Denver, CO", "Portland, OR"
        ]),
        "skills": random.choice([
            ["Python", "JavaScript", "SQL"],
            ["Python", "React", "Docker"],
            ["Java", "Spring", "AWS"],
            ["JavaScript", "Node.js", "MongoDB"],
            ["Python", "TensorFlow", "PyTorch"],
            ["Go", "Kubernetes", "AWS"],
            ["React", "TypeScript", "Node.js"],
            ["Python", "FastAPI", "PostgreSQL"],
            ["TypeScript", "React", "Vue"],
            ["Java", "Kubernetes", "Docker"]
        ]),
        "description": random.choice([
            "We're looking for an experienced engineer to build scalable systems.",
            "Join our team to work on cutting-edge AI and machine learning projects.",
            "Build reliable infrastructure for our growing platform.",
            "Develop user-facing applications used by millions.",
            "Work on data pipelines and analytics at scale.",
            "Help us architect and maintain our microservices ecosystem.",
            "Drive our cloud infrastructure strategy and implementation.",
            "Build and optimize our recommendation systems.",
            "Contribute to open-source projects and internal tools.",
            "Lead our engineering team in building next-gen products."
        ])
    }
    for i in range(100)  # Start with 100 sample jobs
]


def load_sample_jobs(count: int = 100) -> List[Dict]:
    """Load sample jobs for development and testing.

    Args:
        count: Number of sample jobs to return (max 100)

    Returns:
        List of job dicts with id, title, company, location, skills, description
    """
    jobs = SAMPLE_JOBS[:count]
    return jobs


def save_jobs_to_db(job_postings: List[Dict]):
    """Save job postings to the SQLite database.

    Args:
        job_postings: List of job dicts to save
    """
    from .tools import save_jobs
    save_jobs(job_postings)


def get_job_count() -> int:
    """Get the number of jobs in the database."""
    from .tools import get_db
    import sqlite3
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM jobs")
    count = cursor.fetchone()[0]
    conn.close()
    return count