# CLAUDE.md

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