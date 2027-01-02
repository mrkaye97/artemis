# Artemis

**A job search platform that matches you with relevant opportunities based on your preferences.**

Artemis is designed to solve a simple problem: job boards show you everything, but you only care about specific roles. Instead of manually filtering through hundreds of postings, Artemis learns your preferences (salary requirements, location, work environment, keywords, etc.) and surfaces the jobs that actually match what you're looking for.

## Why Artemis?

Most job search platforms overwhelm you with irrelevant postings, recruiter spam, outdated / expired postings, etc.. Artemis flips this model by:

- **Preference-based matching** - Define your requirements once, get matched with relevant postings automatically
- **AI-powered parsing** - Automatically extracts salary, location, experience requirements, and other key details from job descriptions
- **Application tracking** - Manage your job applications in one place
- **Company insights** - View all open positions from companies you're interested in
- **Self-hostable** - Run it on your own infrastructure, keeping your job search data private

## Features

### Core Job Search

- Browse job postings matched to your preferences
- Filter by application status (applied, interviewing, rejected, etc.)
- View detailed job descriptions with parsed metadata
- Track applications through the hiring process

### Smart Preferences

- **Salary expectations** - Set minimum compensation requirements
- **Location** - Target specific cities or remote opportunities
- **Work environment** - Filter for remote, hybrid, or in-office roles
- **Employment type** - Focus on full-time, contract, or other arrangements
- **Keywords** - Match postings containing specific technologies or terms
- **Companies** - Follow companies you're interested in
- **Experience level** - Filter by years of experience required

### Background Processing

- Automated job posting collection and parsing
- AI-powered extraction of key job details
- Continuous matching against your preferences

## Setup

### Quick Start

```bash
# Install all prerequisites and dependencies (Poetry, pnpm, packages)
make setup

# Start all services (Postgres, MinIO, backend, frontend)
make run
```

Then visit http://localhost:3000

### Prerequisites

- [Docker/Docker Desktop](https://www.docker.com/)
- [Node.js](https://nodejs.org/en) >= 20.0.0
- Poetry and pnpm (installed automatically via `make setup`)

### Local Setup

Install all prerequisites and dependencies:

```bash
make setup
```

Start all services:

```bash
make run
```

This will:

1. Install all dependencies for the backend and frontend
2. Start Postgres (port 5442) and MinIO (ports 9000/9001)
3. Run database migrations
4. Start the FastAPI backend on http://localhost:8000
5. Start the React frontend on http://localhost:3000

Note: The first run will take a while.

### Environment Configuration

`make setup` creates a `.env` template in the `backend` directory. Update it with your Anthropic API key:

```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis
S3_ENDPOINT=http://localhost:9000
S3_ACCESS_KEY=user
S3_SECRET_KEY=password
S3_BUCKET=artemis
ANTHROPIC_API_KEY=your_anthropic_api_key  # For AI-powered parsing
```

## Development

### Backend

```bash
# Format code
make fmt

# Run linting
make lint

# Run type checking
make check

# Run tests
make test
```

### Frontend

```bash
# Format code
make frontend-fmt

# Run linting
make frontend-lint
```

### Database Migrations

```bash
# Create a new migration
make migration msg="your migration description"

# Run pending migrations
make migrate

# Rollback migrations
make rollback count=1
```

## Tech Stack

**Backend**: FastAPI, SQLAlchemy, PostgreSQL, Alembic, Claude
**Frontend**: React, TanStack Router, TanStack Query, Radix UI, Tailwind CSS
**Infrastructure**: Docker, MinIO (S3-compatible storage), pgqueuer (background jobs)
**Observability**: OpenTelemetry
