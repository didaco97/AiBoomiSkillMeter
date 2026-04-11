# SkillMeter AI

SkillMeter AI is an AI-powered learning platform that turns scattered free learning resources into structured, trackable learning journeys. Users can create personalized roadmaps, study lesson content, take quizzes, review their progress, and use AI-supported features for mentoring, interview practice, and cognitive learning insights.

`README2.md` contains the previous long-form documentation.

## What The Project Does

- Generates personalized learning roadmaps from a topic and skill level
- Organizes learning into chapters and concepts with progress tracking
- Supports lesson flow with YouTube video lessons, notes, and quizzes
- Tracks learner progress, streaks, notifications, and daily tasks
- Includes a Brain Map / cognitive dashboard with recall and explanation-based evaluation
- Supports mentor discovery, mentor bookings, mentor dashboard access, and live sessions
- Includes a mock interview room, study room, and practice coding lab
- Generates certificates and supports public certificate verification

## What Is Already Built

- Authentication and onboarding flow for learners and mentors
- AI-generated course roadmap creation
- Learning dashboard, roadmap page, lesson page, progress page, and notifications
- Quiz submission, explanation review, and Brain Map scoring flow
- Mentor marketplace, Mentor Studio, booking workflow, and meeting room
- Tavus-based mock interview experience with saved session and report flow
- Practice lab with Monaco editor and multi-language execution support
- Study room with focus-session tracking
- PDF certificate generation and verification page

## Tech Stack

### Frontend

- React 18
- Vite
- React Router
- Tailwind CSS
- shadcn/ui
- Framer Motion
- Recharts
- Monaco Editor

### Backend

- Django 5
- Django REST Framework
- SimpleJWT
- SQLite for local development
- ReportLab
- qrcode

### AI And Integrations

- Google Gemini
- YouTube Data API
- Tavus
- Twilio / WhatsApp
- Gmail SMTP
- Piston API

## Project Structure

- `src/` - React frontend
- `backend/` - Django backend, APIs, models, and migrations
- `public/` - static assets

## Run Locally

### Frontend

```bash
npm install
npm run dev
```

### Backend

```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8001
```

## Environment

The backend reads environment variables from `backend/.env`.

Core keys:

- `GEMINI_API_KEY`
- `YOUTUBE_API_KEY`

Optional integrations:

- `TAVUS_API_KEY`
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `EMAIL_HOST_USER`
- `EMAIL_HOST_PASSWORD`
