from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


# --- Preference Schema ---

class Preference(BaseModel):
    """User preferences for job matching."""
    must_haves: List[str] = Field(default=[], description="Skills or requirements that are essential")
    dealbreakers: List[str] = Field(default=[], description="Skills or requirements that disqualify a job")
    locations: List[str] = Field(default=[], description="Preferred job locations")
    seniority: Optional[str] = Field(default=None, description="Seniority level (e.g., ' junior', 'mid', 'senior', 'lead')")
    industries: List[str] = Field(default=[], description="Preferred industries")


# --- Job Schema ---

class Job(BaseModel):
    """Individual job posting."""
    id: str = Field(..., description="Unique job identifier")
    title: str = Field(..., description="Job title")
    company: str = Field(..., description="Company name")
    location: str = Field(..., description="Job location")
    skills: List[str] = Field(default=[], description="Required/mentioned skills")
    description: str = Field(default="", description="Job description summary")
    match_score: Optional[float] = Field(default=None, description="Calculated fit score")
    reason: Optional[str] = Field(default=None, description="Human-readable match reason")


# --- Match Result Schema ---

class MatchResult(BaseModel):
    """A matched job with fit score and reason."""
    job_id: str = Field(..., description="Job ID")
    fit_score: float = Field(..., description="Match score 0.0-1.0")
    reason: str = Field(..., description="Why this job matches")


# --- API Request/Response Schemas ---

class SearchFilters(BaseModel):
    """Filters for job search."""
    must_haves: Optional[List[str]] = Field(default=None, description="Skills to match")
    dealbreakers: Optional[List[str]] = Field(default=None, description="Skills to avoid")
    locations: Optional[List[str]] = Field(default=None, description="Preferred locations")
    seniority: Optional[str] = Field(default=None, description="Seniority level")
    query: Optional[str] = Field(default=None, description="Search query text")


class SearchResults(BaseModel):
    """Results from a job search."""
    matches: List[MatchResult] = Field(default=[], description="Matched jobs")
    total_found: int = Field(default=0, description="Total matches found")


class ChatMessage(BaseModel):
    """A message in the conversation."""
    role: str = Field(..., description="Sender role (user/assistant)")
    content: str = Field(..., description="Message text")
    timestamp: Optional[str] = Field(default=None, description="ISO timestamp")