<h1 align="center"><img src="public/favicon.svg" width="44" height="44" align="absmiddle" alt="Blue SM logo"> &nbsp;SkillMeter AI</h1>

<p align="center"><strong>A personal roadmap for what to learn next and what to practice again.</strong></p>

<p align="center">
  <a href="#how-learning-works">How learning works</a> &nbsp;·&nbsp;
  <a href="#inside-the-brain-map">Brain Map</a> &nbsp;·&nbsp;
  <a href="#run-locally">Run locally</a> &nbsp;·&nbsp;
  <a href="#explore-the-code">Explore the code</a>
</p>

![The SkillMeter landing page with its blue SM mark, illustrated crowd, and assessment entry point.](docs/readme/landing.png)

<table>
  <tr>
    <td width="200"><a href="https://youtu.be/ognv_MzsaHc?si=DeKNlq7-4gisGsDa"><img src="https://i.ytimg.com/vi/ognv_MzsaHc/mqdefault.jpg" width="200" alt="Play the SkillMeter AI video walkthrough"></a></td>
    <td><strong>Product demo</strong><br>The Learning App That Actually Understands Your Brain<br><a href="https://youtu.be/ognv_MzsaHc?si=DeKNlq7-4gisGsDa">▶ Watch the SkillMeter demo on YouTube</a></td>
  </tr>
</table>

SkillMeter AI helps self-taught learners turn a topic into a course they can finish. Choose a topic and a starting level, work through video lessons, and check your understanding with quizzes. As you study, your **Brain Map** keeps track of concepts that could use another pass.

## How learning works

| Stage | What you do |
| --- | --- |
| **Build your roadmap** | Enter a topic such as Python and choose your level. SkillMeter organizes it into chapters and concepts, with YouTube lessons for each step. |
| **Test your understanding** | Watch a lesson, review its notes, and take the concept quiz. Explain the idea in your own words to get feedback on your reasoning. |
| **Revisit a concept** | Open the Brain Map to find a topic flagged for review. Record how a recall session went so SkillMeter can schedule the next one. |
| **Share your progress** | Finish a roadmap to download a PDF certificate. Its ID opens a public verification page showing the learner, course, and completion record. |

## Inside the Brain Map

Two learners can finish the same lesson and need different practice. The Brain Map brings quiz results, written explanations, and recall history into one view. Its **concept heatmap** highlights individual topics, while the **weekly brief** suggests where to spend the next study session.

![SkillMeter Brain Map showing scored concepts, pending reviews, a learning profile, and a weekly brief.](docs/readme/brain-map.png)

*The dashboard above uses sample learner data.*

### More ways to practice

- **Practice Lab** — Write and save multi-file projects in the Monaco editor. Preview HTML and CSS in the browser, or run supported languages through Piston.
- **Study Room** — Start a timed focus session and use camera-assisted tracking to log focused time and distractions against a lesson.
- **Mentor Connect** — Browse mentors and request a session. Mentors manage availability and bookings in Mentor Studio.
- **Interview Room** — Choose a topic and level for a Tavus mock interview. Review the session transcript and performance report afterward.

## Run locally

Use Node.js with npm and Python 3.12. Start Django and Vite in separate terminals from the repository root.

> In a **fresh GitHub clone**, the frontend imports four helpers from `src/lib/` that are present in the working project but omitted from `main` at `e443b2e`. Copy `authRoutes.js`, `cognitiveSignals.js`, `courseArtwork.js`, and `youtube.js` from the working project into that directory before starting Vite.

### 1. Start the Django API

Create a virtual environment inside `backend`.

```sh
cd backend
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. For a first-time setup, copy `.env.example` to `.env` in this directory and fill in the keys for the features you plan to use.

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8001
```

### 2. Start the web app

Run these commands from the repository root in the second terminal.

```sh
npm ci
npm run dev
```

Open [SkillMeter at localhost:8080](http://localhost:8080). The frontend connects to Django at `127.0.0.1:8001`. Choose **Get Started** to create a learner account and build your first roadmap.

<details>
<summary><strong>Service configuration</strong></summary>

| Feature | Backend environment variables |
| --- | --- |
| Roadmaps, notes, quizzes, and explanation feedback | `GEMINI_API_KEY` |
| YouTube lesson lookup | `YOUTUBE_API_KEY` |
| Live AI interviews | `TAVUS_API_KEY` plus `TAVUS_REPLICA_ID` or `TAVUS_PERSONA_ID` |
| Email notifications | `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` |
| WhatsApp notifications | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_NUMBER` |

The [backend environment template](backend/.env.example) lists the remaining settings, including Tavus callbacks.

</details>

## Explore the code

| Area | Implementation |
| --- | --- |
| Web app | React, Vite, Tailwind CSS, shadcn/ui, and Framer Motion. [Page routes](src/App.jsx) · [Landing page](src/pages/Landing.jsx) |
| Learning and recall | Django REST Framework, SQLite, and Gemini power the learning flow. Recharts renders the Brain Map. [Scoring and recall logic](backend/api/cognitive_services.py) · [Dashboard](src/pages/CognitiveDashboard.jsx) |
| Certificates | ReportLab generates the PDF and QR code. The verification API checks the ID against the completed roadmap. [PDF generation](backend/api/utils/certificate.py) · [Verification tests](backend/api/test_certificate_verification.py) |

For the broader product design, see the [product requirements](SkillMeterAI_PRD.md) and [cognitive learning design](SkillMeterAICognitive_Implementation_Plan.md).
