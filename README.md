# Conversational Job-Match Agent

A Python + FastAPI conversational agent that chats with users about job preferences, remembers them across turns, searches a local jobs dataset, and returns validated matches with fit scores and reasons.

## Project Structure

```
job-match-agent/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app
│   ├── models.py        # Pydantic models
│   ├── tools.py         # Function calls (search_jobs, get_job, remember)
│   ├── memory.py        # Session & preference persistence
│   └── scraper.py       # Job data scraping
├── data/
│   └── jobs.db          # SQLite database
├── .env                 # API keys & config
├── requirements.txt
├── run.py               # Entry point
└── README.md
```

## Features

- **Preference collection**: Collects must-haves, dealbreakers, locations, and seniority
- **Memory persistence**: Remembers preferences across sessions via SQLite
- **Function calling**: `search_jobs(query, filters)`, `get_job(id)`, `remember(preference)`
- **Pydantic-validated outputs**: Every match report has `job_id`, `fit_score`, `reason`
- **Conversational flow**: Multi-turn chat with preference tracking

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python run.py
```

## Demo

The agent chats with you about what you want next and what you would never take, then returns 3 job matches with reasons.

---

*Built with Python, FastAPI, LLM function calling, Pydantic, and SQLite.*