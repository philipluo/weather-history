# CLAUDE.md

Whenever a task is started, refer to the relevant files in .claude/rules/ to ensure compliance.

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Historical weather recording system (历史天气记录系统) that automatically collects, stores, and visualizes historical weather data for major Chinese cities. Uses QWeather (和风天气) API as the data source.

## Technology Stack

- **Backend:** Python 3.14.3 with FastAPI
- **Database:** SQLite (with JSON field support)
- **Frontend:** Vue 3 + Element Plus + ECharts
- **Data Source:** QWeather API (free tier: 1000 requests/day)

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  QWeather API   │────▶│   FastAPI       │────▶│    SQLite       │
│  (data source)  │     │   Backend       │     │   Database      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │   Vue 3 +       │
                        │   Element Plus  │
                        └─────────────────┘
```

## Database Schema

**Cities table:**
- id (INTEGER PK), name, province, qweather_id, latitude, longitude, is_capital, created_at

**Weather records table:**
- id (INTEGER PK), city_id (FK), record_date, weather_json (JSON), temp_max, temp_min, temp_avg, humidity_avg, weather_text, created_at
- Unique constraint: (city_id, record_date)

## API Design

**Public APIs:**
- `GET /api/weather/{city_id}` - Query historical weather with date range filtering
- `GET /api/cities/search` - Search cities by name/province
- `GET /api/weather/trends/{city_id}` - Get weather trends for N days

**Admin APIs:**
- `POST /api/admin/fetch` - Manually trigger data collection (supports city_id, start_date, end_date parameters)

## Data Collection

- Scheduled daily collection (default: 1:00 AM)
- Automatic retry on failure (max 3 attempts)
- Rate limiting to respect QWeather API limits (1000 req/day)
- Supports backfilling historical data via admin API

## Constraints

- Only Chinese cities (50-100 major cities)
- Historical weather only (no forecasting)
- Local deployment (no cloud services)
- QWeather free tier: 1000 requests/day

## Database Safety Rules

**NEVER run tests against the production database.** Always verify pytest uses a separate test database configuration (e.g., TEST_DATABASE_URL or pytest fixtures with isolated test data). Running `Base.metadata.drop_all()` or similar on production data is catastrophic.

## Workflow Preferences

**Always confirm with the user before implementing new features.** If the user describes a requirement or bug, ask "Should I implement this now?" before making code changes. The user prefers to record requirements before diving into implementation.

## Documentation Guidelines

**After editing documentation, scan the entire document for cross-references, section numbers, or links that may need updating due to your changes.** This prevents inconsistent documentation that the user has to catch and correct.

## Database Operations

**When writing SQL data correction scripts, include a dry-run preview showing affected row count and sample data before executing.** Double-check WHERE clause logic before running any UPDATE or DELETE statements.