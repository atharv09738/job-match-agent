import os
import json
from typing import Optional, Dict, Any, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .models import (
    Preference, Job, MatchResult, SearchFilters, SearchResults,
    ChatMessage
)
from .tools import (
    init_db, save_jobs, search_jobs, get_job,
    remember_preference, get_user_preferences,
    remember_conversation
)

# Initialize database on import
init_db()

app = FastAPI(
    title="Conversational Job-Match Agent",
    description="LLM-powered job matching agent with preference memory",
    version="0.1.0"
)


# --- Request/Response Models ---

class ChatRequest(BaseModel):
    """Request to send a message to the agent."""
    user_id: str = "current_user"
    content: str


class ChatResponse(BaseModel):
    """Response from the agent with matches."""
    response: str
    matches: List[MatchResult] = []
    preferences: Dict[str, Any]
    conversation_continued: bool = True


# --- Helper Functions ---

def calculate_fit_score(job: Dict, preferences: Dict) -> float:
    """Calculate a fit score between a job and user preferences.

    Score is based on:
    - Skill matches (must_haves + locations)
    - Dealbreaker avoidance
    - Seniority match
    """
    score = 0.0
    total_weight = 0.0

    job_skills = set(job.get("skills", []))
    job_location = job.get("location", "").lower()
    must_haves = set(preferences.get("must_haves", []))
    dealbreakers = set(preferences.get("dealbreakers", []))
    locations = set(preferences.get("locations", []))
    seniority = preferences.get("seniority", None)

    # Check dealbreakers first - if any dealbreaker matches, score is 0
    if dealbreakers and job_skills & dealbreakers:
        return 0.0

    # Must haves contribution
    if must_haves:
        match_count = len(job_skills & must_haves)
        score += match_count * 0.2
        total_weight += 0.2 * len(must_haves)

    # Location contribution
    if locations:
        if job_location in [loc.lower() for loc in locations]:
            score += 0.3
        total_weight += 0.3

    # Seniority contribution
    if seniority:
        seniority_keywords = ["junior", "mid", "senior", "lead", "principal", "staff"]
        if seniority.lower() in seniority_keywords:
            # Simple check - if seniority is mentioned in description
            desc = job.get("description", "").lower()
            if seniority.lower() in desc:
                score += 0.3
            total_weight += 0.3

    # Normalize score
    if total_weight > 0:
        score = min(score / total_weight, 1.0)
    else:
        score = 0.5  # Default neutral score

    return round(score, 2)


def generate_reason(job: Dict, preferences: Dict, fit_score: float) -> str:
    """Generate a human-readable reason for the job match."""
    reasons = []

    job_title = job.get("title", "")
    company = job.get("company", "")
    location = job.get("location", "")
    matched_skills = set(job.get("skills", [])) & set(preferences.get("must_haves", []))

    if matched_skills:
        reasons.append(f"Matches your must-have skills: {', '.join(list(matched_skills)[:3])}")

    if fit_score >= 0.7:
        reasons.append(f"Strong fit with {fit_score}* match rating")
    elif fit_score >= 0.4:
        reasons.append(f"Good fit with {fit_score}* match rating")
    else:
        reasons.append(f"Partial fit with {fit_score}* match rating")

    if preferences.get("locations"):
        job_loc = location or "unspecified"
        reasons.append(f"Location: {job_loc}")

    if not reasons:
        reasons.append(f"Job at {company} - {job_title}")

    return " | ".join(reasons)


# --- API Endpoints ---


@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {"message": "Job-Match Agent API is running"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle a chat message from the user.

    Processes user input, updates preferences if needed,
    searches for jobs, and returns matches.
    """
    user_id = request.user_id
    user_message = request.content.strip()

    # Remember this conversation turn
    remember_conversation(user_id, "user", user_message)

    # Get current preferences
    preferences = get_user_preferences(user_id)

    # Check if user is expressing new preferences or dealbreakers
    lower_msg = user_message.lower()

    # Simple preference detection - can be enhanced with LLM
    if any(keyword in lower_msg for keyword in ["want", "looking for", "need", "require"]):
        # Extract potential preferences - simple heuristic
        words = user_message.split()
        # Remove common words and look for meaningful terms
        meaningful = [w for w in words if w.isalpha() and len(w) > 2]
        # Store first meaningful word as a must_have example
        if meaningful and not any(pref for pref in preferences.values()):
            remember_preference(user_id, "must_have", meaningful[0])

    if any(keyword in lower_msg for keyword in ["never", "wouldn't", "hate", "dislike", "avoid"]):
        # Extract potential dealbreakers
        words = user_message.split()
        meaningful = [w for w in words if w.isalpha() and len(w) > 2]
        if meaningful:
            remember_preference(user_id, "dealbreaker", meaningful[0])

    if any(keyword in lower_msg for keyword in ["location", "city", "area", "remote"]):
        words = user_message.split()
        # Look for location mentions after "in", "from", "at"
        for i, word in enumerate(words):
            if word in ["in", "from", "at"] and i + 1 < len(words):
                remember_preference(user_id, "location", words[i + 1])
                break

    if any(keyword in lower_msg for keyword in ["senior", "junior", "mid", "lead", "experience"]):
        remember_preference(user_id, "seniority", user_message.split()[-1] if user_message.split() else "")

    # Search for jobs
    query = user_message if not any(keyword in lower_msg for keyword in ["want", "looking", "need"]) else ""

    search_filters = {
        "must_haves": preferences.get("must_haves", []),
        "dealbreakers": preferences.get("dealbreakers", []),
        "locations": preferences.get("locations", []),
        "seniority": preferences.get("seniority", None),
    }

    results = search_jobs(query=query, filters=search_filters)

    # Calculate fit scores and generate reasons
    matches = []
    for job in results[:5]:  # Return top 5 matches
        fit_score = calculate_fit_score(job, preferences)
        reason = generate_reason(job, preferences, fit_score)
        matches.append(MatchResult(
            job_id=job["id"],
            fit_score=fit_score,
            reason=reason
        ))

    # Sort by fit score descending
    matches.sort(key=lambda m: m.fit_score, reverse=True)

    # Build response
    response_text = _build_response_text(user_message, preferences, matches)

    # Remember updated preferences
    remember_preference(user_id, "must_have", str(preferences.get("must_haves", [])[:1]) if preferences.get("must_haves") else "")
    remember_preference(user_id, "dealbreaker", str(preferences.get("dealbreakers", [])[:1]) if preferences.get("dealbreakers") else "")

    return ChatResponse(
        response=response_text,
        matches=matches,
        preferences=preferences,
        conversation_continued=True
    )


def _build_response_text(message: str, preferences: Dict, matches: List[MatchResult]) -> str:
    """Build the conversational response text."""
    parts = []

    # Acknowledge preferences if any are set
    if preferences.get("must_haves"):
        parts.append(f"I noted you're looking for: {', '.join(preferences['must_haves'])}")

    if preferences.get("dealbreakers"):
        parts.append(f"I noted you'd avoid: {', '.join(preferences['dealbreakers'])}")

    if preferences.get("locations"):
        parts.append(f"Preferred locations: {', '.join(preferences['locations'])}")

    if preferences.get("seniority"):
        parts.append(f"Seniority level: {preferences['seniority']}")

    # Add job matches
    if matches:
        parts.append(f"\nHere are some matching jobs:")
        for i, match in enumerate(matches, 1):
            parts.append(f"{i}. {match.reason} (fit: {match.fit_score})")
    else:
        parts.append(
            "\nNo matching jobs found. Would you like to adjust your preferences "
            "or try a different search?"
        )

    # Ask about preferences if none set yet
    if not any([
        preferences.get("must_haves"),
        preferences.get("dealbreakers"),
        preferences.get("locations"),
        preferences.get("seniority")
    ]):
        parts.append(
            "\n\nTo give you better matches, tell me what you're looking for in your next role, "
            "such as desired skills, preferred locations, or dealbreakers (things you'd never take)."
        )

    return " ".join(parts)


@app.get("/preferences/{user_id}")
async def get_preferences(user_id: str):
    """Get current user preferences."""
    prefs = get_user_preferences(user_id)
    return {"user_id": user_id, "preferences": prefs}


@app.post("/preferences/{user_id}")
async def set_preferences(user_id: str, preferences: Dict[str, Any]):
    """Set user preferences explicitly."""
    for key, value in preferences.items():
        if key in ["must_haves", "dealbreakers", "locations"] and isinstance(value, list):
            for item in value:
                remember_preference(user_id, key, str(item))
        elif key == "seniority" and value:
            remember_preference(user_id, "seniority", str(value))

    return {"user_id": user_id, "message": "Preferences updated"}


@app.post("/jobs/scrape")
async def scrape_jobs():
    """Placeholder for job scraping endpoint.

    In a full implementation, this would scrape or load 1000-5000 job postings.
    """
    # For now, return a simple status
    return {"message": "Job scraping endpoint - implement scraper or load dataset"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 