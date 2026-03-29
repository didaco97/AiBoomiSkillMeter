# SkillMeter AI — Complete Implementation Plan
### Cognitive Learning Intelligence Platform

> *"Every AI model has a training loop. Human learning never did. Until now."*

---

## Table of Contents

1. [Vision & Positioning](#1-vision--positioning)
2. [The Core Analogy — Why It Works](#2-the-core-analogy--why-it-works)
3. [Reality Checks Before You Build](#3-reality-checks-before-you-build)
4. [Product Architecture — Reframed](#4-product-architecture--reframed)
5. [Cognitive Engine — Technical Design](#5-cognitive-engine--technical-design)
6. [Phase-by-Phase Build Plan](#6-phase-by-phase-build-plan)
7. [New Database Models](#7-new-database-models)
8. [New API Endpoints](#8-new-api-endpoints)
9. [Frontend — New Pages & Components](#9-frontend--new-pages--components)
10. [Gemini Prompt Engineering](#10-gemini-prompt-engineering)
11. [Marketing Pitch Script](#11-marketing-pitch-script)
12. [Strategic Directions](#12-strategic-directions)

---

## 1. Vision & Positioning

### What SkillMeter AI Actually Is

SkillMeter AI is not a course platform. It is not a quiz app. It is not a YouTube aggregator.

It is the first platform that builds a **live cognitive model of how a specific human learns a specific concept** — and uses that model to run a personalized retraining loop, closing the gap between exposure and mastery.

Every other edtech platform answers one question: *"Did the user complete the content?"*

SkillMeter AI answers a different question: *"Did the user's brain actually process it — and where did it break down?"*

### The Category Name

**Cognitive Learning Intelligence (CLI)** — a new category sitting at the intersection of:

- Adaptive learning (Duolingo-style personalization)
- Learning science (spaced repetition, cognitive load theory, desirable difficulties)
- AI behavioral modeling (Gemini-powered signal analysis)
- Focus biometrics (Study Room — computer vision during learning)

No mainstream platform does more than two of these. SkillMeter AI does all four — and connects them into a single loop.

### Positioning Statement

> *"SkillMeter AI is the only learning platform that models how your brain processes each concept — not just whether you watched the video — and uses that model to run a targeted retraining loop until mastery is proven."*

---

## 2. The Core Analogy — Why It Works

### The AI Training Parallel

When training a neural network:

```
Forward pass → Measure loss → Identify failing layers → Backpropagate → Update weights → Repeat
```

When a human learns on SkillMeter AI:

```
Study concept → Measure behavioral signals → Identify cognitive lag → Generate targeted retraining → Re-assess → Repeat
```

| AI Training Step       | SkillMeter AI Equivalent                                    |
|------------------------|-------------------------------------------------------------|
| Forward pass           | User studies video + notes                                  |
| Loss function          | Behavioral signal scoring (time, replays, quiz latency)     |
| Identify failing layer | Lag classification (working memory / abstract / retention)  |
| Backpropagation        | Targeted intervention (analogy, breakdown, recall session)  |
| Weight update          | Updated cognitive profile per concept                       |
| Convergence check      | Retention delta across spaced recall sessions               |

### Why the Analogy Is Defensible

The analogy is not just marketing. It maps to real cognitive science:

- **Loss measurement** → proxy behavioral signals are validated predictors of learning outcomes (response latency, error patterns, re-engagement)
- **Backpropagation** → spaced repetition and targeted retrieval practice are the scientifically strongest interventions for retention
- **Layer-specific failure** → cognitive load theory identifies distinct failure modes (intrinsic, extraneous, germane load) that map to our lag types
- **Weight convergence** → retention decay curves from recall sessions measure exactly whether mastery is consolidating or degrading

The framing is genuine. Use it confidently — with the precision boundary described in Section 3.

---

## 3. Reality Checks Before You Build

These are the boundaries you must stay honest about, both for scientific credibility and legal safety.

### What You Are Measuring vs. What You Are Not

**You ARE measuring:**
- Behavioral proxies of cognition (response latency, replay frequency, answer changes)
- Domain-specific retention rates (measurable, reliable)
- Learning velocity per topic (measurable)
- Comprehension depth as evaluated by Gemini (measurable with clear methodology)
- Attention consistency via computer vision (already built in Study Room)

**You are NOT measuring:**
- Raw IQ or general cognitive ability
- Direct neural activity
- Permanent cognitive traits
- Anything that requires psychometric validation studies

### Language Rules for the Product

| Say This                                 | Not This                          |
|------------------------------------------|-----------------------------------|
| "Your learning profile for this concept" | "Your brain score"                |
| "We model your cognitive patterns"       | "We measure your brain"           |
| "Concept-specific retention strength"    | "Your memory ability"             |
| "Behavioral signals predict..."          | "We know how your brain works"    |
| "Learning lag in this domain"            | "Cognitive deficiency"            |

This is not excessive caution — it is the difference between a product users trust for years and one that gets dismantled by a single bad press article.

### What Is Buildable vs. What Is Research-Grade

| Feature                              | Status          | Notes                                       |
|--------------------------------------|-----------------|---------------------------------------------|
| Behavioral signal collection         | Buildable now   | Instrument Learn.jsx                        |
| Gemini cognitive scoring             | Buildable now   | Needs careful prompt engineering            |
| Spaced repetition engine             | Buildable now   | SM-2 algorithm, pure Python                 |
| Adaptive difficulty quizzes          | Buildable now   | IRT-style, 8–10 questions converge         |
| Concept-level lag classification     | Buildable now   | 5 lag types with behavioral signal mapping  |
| Explanation quality evaluation       | Buildable now   | Open-text input → Gemini evaluation         |
| "True" IQ or cognitive ability score | Not buildable   | Requires psychometric validation studies    |
| Direct neural load measurement       | Not buildable   | Requires EEG hardware                       |
| Reliable cross-domain predictions    | Partial         | Needs longitudinal data at scale            |

---

## 4. Product Architecture — Reframed

### The Old Architecture (Content-Centric)

```
User → Course → Video → Quiz → Certificate
```

### The New Architecture (Cognition-Centric)

```
User → Onboarding Profile
     → AI generates Roadmap (existing)
     → Study Loop begins:
         Concept exposure (video + notes)
         ↓
         Behavioral signal collection (invisible)
         ↓
         Gemini cognitive scoring
         ↓
         Lag classification
         ↓
         Targeted intervention (recall / analogy / breakdown / lab exercise)
         ↓
         Re-assessment
         ↓
         Retention delta tracked
         ↓
         Cognitive profile updated
         ↓
         Next concept (or recall session if retention is at risk)
```

### Feature Hierarchy After Reframe

The cognitive engine is now the core. Everything else serves it:

**Core (cognitive engine — new build):**
- Behavioral signal collection
- Gemini cognitive scoring
- Lag classification
- Spaced recall engine
- Cognitive dashboard

**Inner ring (directly feeds the core — existing features, enhanced):**
- AI-generated quizzes (now adaptive difficulty, recall-aware)
- Study Room focus tracking (now feeds attention signal into cognitive score)
- AI notes (now linked to explanation evaluation)
- Daily tasks (now include recall sessions)

**Outer ring (valuable but not core — existing features, unchanged for now):**
- Mentor connect
- Practice Lab
- Certificate system
- Mock interview simulator
- Notifications

---

## 5. Cognitive Engine — Technical Design

### The Five Cognitive Dimensions

Every concept gets scored across five dimensions, derived from behavioral signals:

| Dimension              | Signal Sources                                  | What It Measures                          |
|------------------------|-------------------------------------------------|-------------------------------------------|
| Comprehension Speed    | Time to first correct answer, pause duration    | How fast new information is processed     |
| Retention Strength     | Score delta across recall sessions              | How well knowledge consolidates over time |
| Reasoning Depth        | Explanation quality evaluation, quiz error type | Surface vs. conceptual vs. transferable   |
| Attention Consistency  | Study Room focus data, engagement drop-off      | Sustained focus during concept study      |
| Confidence Stability   | Answer change frequency, response latency       | Certainty of knowledge, not guessing      |

### The Five Lag Types

When Gemini classifies a user's failure mode for a concept, it assigns one of five lag types:

| Lag Type            | Behavioral Signature                                         | Intervention                                      |
|---------------------|--------------------------------------------------------------|---------------------------------------------------|
| Working Memory Lag  | Fails multi-step questions, high pause frequency             | Break concept into smaller atomic chunks          |
| Abstract Reasoning  | Understands examples but fails theoretical questions         | Gemini generates a real-world analogy             |
| Retention Lag       | Good initial score, poor recall 48hrs later                  | Escalate recall frequency (SM-2 interval cut)     |
| Attention Lag       | High distraction in Study Room during this concept           | Shorten sessions, flag optimal time-of-day        |
| Transfer Lag        | Cannot apply concept to novel problems (quiz error pattern)  | Auto-generate Practice Lab exercise for concept   |

### Behavioral Signal Map

These are the raw events collected from the user — all invisible, no user action needed:

```
During video study:
  VIDEO_REPLAY      { segment_start, segment_end, replay_count }
  VIDEO_PAUSE       { timestamp, duration_ms }
  VIDEO_SPEED_CHANGE { speed }  // 2x = overconfidence signal
  VIDEO_ABANDON     { watch_percentage }

During notes reading:
  NOTES_SCROLL      { velocity_px_per_sec, section_id }
  NOTES_DWELL       { section_id, dwell_ms }  // slow = engaged
  NOTES_REVISIT     { section_id, revisit_count }

During quiz:
  QUIZ_ANSWER       { question_id, time_ms, answer, is_correct }
  QUIZ_CHANGE       { question_id, from_answer, to_answer, time_ms }
  QUIZ_ABANDON      { question_id }  // closed before submitting

From Study Room (existing):
  FOCUS_SESSION     { focus_pct, distraction_count, duration }
```

---

## 6. Phase-by-Phase Build Plan

---

### Phase 1 — Behavioral Signal Engine
**Duration: Week 1–2 | Effort: Medium | Risk: Low**

#### Goal
Instrument the existing `Learn.jsx` page to silently collect behavioral events during every concept study session. No UI changes. No user friction. Pure data layer.

#### What to Build

**Frontend: `src/pages/Learn.jsx` instrumentation**

Add a `CognitiveSignalCollector` utility class:

```javascript
// src/lib/cognitiveSignals.js

class CognitiveSignalCollector {
  constructor(userId, conceptId) {
    this.userId = userId;
    this.conceptId = conceptId;
    this.buffer = [];
    this.flushInterval = setInterval(() => this.flush(), 10000); // flush every 10s
  }

  log(eventType, metadata) {
    this.buffer.push({
      event_type: eventType,
      metadata,
      timestamp: new Date().toISOString()
    });
  }

  async flush() {
    if (this.buffer.length === 0) return;
    const events = [...this.buffer];
    this.buffer = [];
    try {
      await api.post('/api/cognitive/signals/', {
        user_id: this.userId,
        concept_id: this.conceptId,
        events
      });
    } catch (e) {
      this.buffer = [...events, ...this.buffer]; // re-queue on failure
    }
  }

  destroy() {
    clearInterval(this.flushInterval);
    this.flush();
  }
}
```

**YouTube iframe API events to wire up:**

```javascript
// In Learn.jsx, after player init:
player.addEventListener('onStateChange', (event) => {
  if (event.data === YT.PlayerState.PAUSED) {
    collector.log('VIDEO_PAUSE', { timestamp: player.getCurrentTime() });
  }
});

// Track seek (replay detection):
let lastTime = 0;
setInterval(() => {
  const current = player.getCurrentTime();
  if (current < lastTime - 2) { // jumped back = replay
    collector.log('VIDEO_REPLAY', {
      from: lastTime,
      to: current,
    });
  }
  lastTime = current;
}, 1000);
```

**Notes scroll tracking (Intersection Observer):**

```javascript
// Wrap each notes section in an observed div
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      dwellStart[entry.target.id] = Date.now();
    } else if (dwellStart[entry.target.id]) {
      collector.log('NOTES_DWELL', {
        section_id: entry.target.id,
        dwell_ms: Date.now() - dwellStart[entry.target.id]
      });
    }
  });
}, { threshold: 0.5 });
```

**Quiz timing in Learn.jsx:**

```javascript
// Track per-question timing and answer changes
const [questionStartTime, setQuestionStartTime] = useState(null);
const [selectedAnswers, setSelectedAnswers] = useState({});

const handleAnswerSelect = (questionId, answer) => {
  const timeTaken = Date.now() - questionStartTime;
  if (selectedAnswers[questionId]) {
    collector.log('QUIZ_CHANGE', {
      question_id: questionId,
      from_answer: selectedAnswers[questionId],
      to_answer: answer,
      time_ms: timeTaken
    });
  }
  collector.log('QUIZ_ANSWER', {
    question_id: questionId,
    time_ms: timeTaken,
    answer
  });
  setSelectedAnswers(prev => ({ ...prev, [questionId]: answer }));
};
```

**Backend: new endpoint**

```python
# backend/api/views.py — add:

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def log_cognitive_signals(request):
    """Batch-receive behavioral events from frontend."""
    concept_id = request.data.get('concept_id')
    events = request.data.get('events', [])

    logs = [
        CognitiveBehaviorLog(
            user=request.user,
            concept_id=concept_id,
            event_type=e['event_type'],
            metadata=e['metadata'],
            timestamp=e['timestamp']
        )
        for e in events
    ]
    CognitiveBehaviorLog.objects.bulk_create(logs)
    return Response({'status': 'ok'})
```

#### Phase 1 Outcome
Every concept study session now produces a rich behavioral fingerprint stored in the database. The user sees nothing different. This data is the foundation of everything that follows.

---

### Phase 2 — Gemini Cognitive Scoring Service
**Duration: Week 3–4 | Effort: High | Risk: Medium**

#### Goal
After a user completes a concept, pass their behavioral log to Gemini and receive a structured cognitive score with lag classification and recommended intervention. Store it as `ConceptCognitiveScore`.

#### What to Build

**New service class in `backend/api/services.py`:**

```python
class CognitiveScoringService:
    def __init__(self):
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-2.0-flash')

    def score_concept(self, user, concept):
        """Analyze behavioral logs and return cognitive score for a concept."""
        logs = CognitiveBehaviorLog.objects.filter(
            user=user, concept=concept
        ).values('event_type', 'metadata', 'timestamp')

        # Aggregate signals
        signals = self._aggregate_signals(list(logs))

        prompt = f"""
You are a cognitive learning analyst. A student studied this concept:

Concept: {concept.title}
Topic context: {concept.description}

Here are their behavioral signals:
- Video replays: {signals['replay_count']} (threshold: >3 = confusion)
- Average pause duration: {signals['avg_pause_ms']}ms
- Notes dwell time: {signals['avg_notes_dwell_ms']}ms per section
- Quiz avg response time: {signals['avg_quiz_time_ms']}ms per question
- Answer changes: {signals['answer_changes']} times
- Quiz score: {signals['quiz_score']}%
- Focus % (from Study Room if available): {signals.get('focus_pct', 'N/A')}

Analyze these signals and return a JSON object with EXACTLY this structure:
{{
  "comprehension_speed": <0-100 integer>,
  "retention_risk": "<low|medium|high>",
  "reasoning_depth": "<surface|conceptual|transferable>",
  "confidence_stability": <0-100 integer>,
  "lag_type": "<working_memory|abstract_reasoning|retention|attention|transfer|none>",
  "lag_severity": "<low|medium|high|none>",
  "recommended_action": "<specific 1-2 sentence instruction for the learner>",
  "ai_explanation": "<2-3 sentence explanation of what the signals reveal>"
}}

Return only valid JSON, no other text.
"""
        response = self.model.generate_content(prompt)
        import json
        data = json.loads(response.text.strip())

        # Save to database
        score = ConceptCognitiveScore.objects.update_or_create(
            user=user,
            concept=concept,
            defaults={
                'comprehension_speed': data['comprehension_speed'],
                'retention_risk': data['retention_risk'],
                'reasoning_depth': data['reasoning_depth'],
                'confidence_stability': data['confidence_stability'],
                'lag_type': data['lag_type'],
                'lag_severity': data['lag_severity'],
                'recommended_action': data['recommended_action'],
                'ai_explanation': data['ai_explanation'],
                'raw_signals': signals
            }
        )[0]
        return score

    def _aggregate_signals(self, logs):
        """Reduce raw event log into summary statistics."""
        replays = [l for l in logs if l['event_type'] == 'VIDEO_REPLAY']
        pauses = [l for l in logs if l['event_type'] == 'VIDEO_PAUSE']
        dwells = [l for l in logs if l['event_type'] == 'NOTES_DWELL']
        answers = [l for l in logs if l['event_type'] == 'QUIZ_ANSWER']
        changes = [l for l in logs if l['event_type'] == 'QUIZ_CHANGE']

        return {
            'replay_count': len(replays),
            'avg_pause_ms': sum(p['metadata'].get('duration_ms', 0) for p in pauses) / max(len(pauses), 1),
            'avg_notes_dwell_ms': sum(d['metadata'].get('dwell_ms', 0) for d in dwells) / max(len(dwells), 1),
            'avg_quiz_time_ms': sum(a['metadata'].get('time_ms', 0) for a in answers) / max(len(answers), 1),
            'answer_changes': len(changes),
            'quiz_score': self._calculate_quiz_score(answers),
        }
```

**Trigger scoring on concept completion:**

In the existing `mark_concept_complete` view, add:

```python
# After existing completion logic:
from .services import CognitiveScoringService
import threading

def _run_scoring(user, concept):
    try:
        CognitiveScoringService().score_concept(user, concept)
        # Also schedule first recall session
        SpacedRepetitionService().schedule_recall(user, concept)
    except Exception as e:
        print(f"Cognitive scoring failed: {e}")

# Fire async (don't block the response):
threading.Thread(target=_run_scoring, args=(request.user, concept)).start()
```

**Explanation Evaluator — new UI component:**

Add to `Learn.jsx` after quiz completion:

```jsx
// New component: ExplanationEvaluator.jsx
const ExplanationEvaluator = ({ concept, onComplete }) => {
  const [explanation, setExplanation] = useState('');
  const [result, setResult] = useState(null);

  const evaluate = async () => {
    const res = await api.post(`/api/concepts/${concept.id}/evaluate-explanation/`, {
      explanation
    });
    setResult(res.data);
    onComplete(res.data.score);
  };

  return (
    <div>
      <h3>Explain it back in your own words</h3>
      <p>This is optional but dramatically improves your retention.</p>
      <textarea
        value={explanation}
        onChange={e => setExplanation(e.target.value)}
        placeholder={`Explain ${concept.title} as if teaching someone else...`}
        rows={5}
      />
      <button onClick={evaluate}>Evaluate my understanding</button>
      {result && (
        <div>
          <p>Depth score: {result.depth_score}/10</p>
          <p>{result.feedback}</p>
          {result.missing_gaps.length > 0 && (
            <p>Gaps: {result.missing_gaps.join(', ')}</p>
          )}
        </div>
      )}
    </div>
  );
};
```

#### Phase 2 Outcome
Every completed concept now has a cognitive fingerprint. You know not just if they passed — you know *how their brain processed it*. This is the core differentiator.

---

### Phase 3 — Spaced Repetition + Recall Engine
**Duration: Week 5–6 | Effort: Medium | Risk: Low**

#### Goal
Build the "retraining loop." After scoring, automatically schedule recall sessions using the SM-2 algorithm. High `retention_risk` = shorter interval. Each recall generates a fresh Gemini quiz.

#### What to Build

**SM-2 implementation in Python:**

```python
# backend/api/utils/spaced_repetition.py

from datetime import date, timedelta

INITIAL_INTERVALS = {
    'low': [1, 3, 7, 14, 30, 60],      # low retention risk
    'medium': [1, 2, 5, 10, 21, 45],   # medium risk
    'high': [1, 1, 3, 7, 14, 30],      # high risk — recall next day
}

def calculate_next_interval(retention_risk, repetition_number, performance_score):
    """
    Returns next recall date based on SM-2 adapted for retention risk.
    performance_score: 0-100 from recall quiz
    """
    intervals = INITIAL_INTERVALS.get(retention_risk, INITIAL_INTERVALS['medium'])

    if performance_score < 40:
        # Failed recall — restart sequence
        next_rep = 0
    elif performance_score < 70:
        # Partial — don't advance
        next_rep = max(0, repetition_number - 1)
    else:
        # Success — advance
        next_rep = min(repetition_number + 1, len(intervals) - 1)

    days = intervals[next_rep]
    return date.today() + timedelta(days=days), next_rep
```

**SpacedRepetitionService class:**

```python
class SpacedRepetitionService:
    def schedule_recall(self, user, concept, performance_score=None, current_rep=0):
        """Schedule or update a recall session for a user+concept."""
        score_obj = ConceptCognitiveScore.objects.filter(
            user=user, concept=concept
        ).first()

        retention_risk = score_obj.retention_risk if score_obj else 'medium'
        next_date, next_rep = calculate_next_interval(
            retention_risk,
            current_rep,
            performance_score or 100
        )

        RecallSession.objects.update_or_create(
            user=user,
            concept=concept,
            completed=False,
            defaults={'scheduled_date': next_date, 'repetition_number': next_rep}
        )

        # Inject into DailyTask system
        DailyTask.objects.get_or_create(
            user=user,
            concept=concept,
            task_type='recall',
            scheduled_date=next_date,
            defaults={'title': f'Recall: {concept.title}', 'completed': False}
        )
```

**Adaptive recall quiz generation:**

```python
class QuizGeneratorService:  # extend existing class
    def generate_recall_quiz(self, concept, previous_score, repetition_number):
        """Generate a fresh quiz for recall — harder if last score was high."""
        difficulty = 'hard' if previous_score > 75 else 'medium' if previous_score > 50 else 'easy'

        prompt = f"""
Generate 5 {difficulty} multiple-choice questions to test recall of:
Concept: {concept.title}
Notes: {concept.notes[:1500] if concept.notes else concept.description}

IMPORTANT: These must be DIFFERENT from any previous quiz. Test understanding, not memorization.
Emphasize application and reasoning for {difficulty} difficulty.

Return JSON array: [{{"question": "...", "options": ["A","B","C","D"], "correctAnswer": "A", "explanation": "..."}}]
"""
        # ... same generation logic as existing QuizGeneratorService
```

#### Phase 3 Outcome
The platform now actively fights forgetting. Recall sessions appear automatically in the user's daily task feed — zero user configuration required. This alone is more than any MOOC platform currently does.

---

### Phase 4 — Cognitive Dashboard (New Page: `/cognitive`)
**Duration: Week 7–8 | Effort: High | Risk: Low**

#### Goal
Build the flagship UI. This is what you show in every demo, every pitch, every landing page screenshot. It makes the invisible visible — turns the scoring engine into something a user can look at and immediately understand.

#### What to Build

**New route in `App.jsx`:**

```jsx
<Route path="/cognitive" element={<ProtectedRoute><CognitiveDashboard /></ProtectedRoute>} />
```

**New page: `src/pages/CognitiveDashboard.jsx`**

Sections to build (in order of visual impact):

**Section 1 — Concept Heatmap**

A grid of all completed concepts. Each cell color-coded by cognitive score. Green = mastered, amber = moderate lag, red = high lag. Click any cell to see lag detail.

```jsx
// Use Recharts Treemap or custom CSS grid
// Data shape from API:
// { concept_id, title, comprehension_speed, lag_type, lag_severity }

const getColor = (speed, severity) => {
  if (severity === 'high') return '#E24B4A';   // red
  if (severity === 'medium') return '#EF9F27'; // amber
  if (speed > 75) return '#1D9E75';            // green
  return '#888780';                            // gray (unscored)
};
```

**Section 2 — Cognitive Radar Chart**

Five-axis chart using Recharts `RadarChart` (already installed):

```jsx
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer } from 'recharts';

const radarData = [
  { dimension: 'Comprehension', score: profile.comprehension_speed },
  { dimension: 'Retention', score: profile.retention_strength },
  { dimension: 'Reasoning', score: profile.reasoning_depth_score },
  { dimension: 'Attention', score: profile.attention_consistency },
  { dimension: 'Confidence', score: profile.confidence_stability },
];

<ResponsiveContainer width="100%" height={300}>
  <RadarChart data={radarData}>
    <PolarGrid />
    <PolarAngleAxis dataKey="dimension" />
    <Radar dataKey="score" fill="#7F77DD" fillOpacity={0.4} stroke="#534AB7" />
  </RadarChart>
</ResponsiveContainer>
```

**Section 3 — Lag Report Panel**

```jsx
const LagReportPanel = ({ lagZones }) => (
  <div>
    <h2>Your cognitive lag zones</h2>
    {lagZones.map(lag => (
      <div key={lag.concept_id} className="lag-card">
        <div className="concept-title">{lag.concept_title}</div>
        <span className={`lag-badge lag-${lag.lag_type}`}>
          {LAG_LABELS[lag.lag_type]}
        </span>
        <span className={`severity-${lag.lag_severity}`}>
          {lag.lag_severity} severity
        </span>
        <p className="ai-recommendation">{lag.recommended_action}</p>
      </div>
    ))}
  </div>
);

const LAG_LABELS = {
  working_memory: 'Working memory',
  abstract_reasoning: 'Abstract reasoning',
  retention: 'Retention',
  attention: 'Attention',
  transfer: 'Transfer',
  none: 'No lag detected'
};
```

**Section 4 — Learning Velocity Graph**

```jsx
// Recharts LineChart of comprehension speed over time (by concept completion date)
<LineChart data={velocityData}>
  <XAxis dataKey="date" />
  <YAxis domain={[0, 100]} />
  <Tooltip />
  <Line type="monotone" dataKey="comprehension_speed" stroke="#534AB7" />
</LineChart>
```

**Section 5 — Retention Decay Curves**

Per-concept graph showing score at completion vs. each recall session. Visualizes memory degradation over time. Triggers emotional urgency to complete recall tasks.

**New API endpoint:**

```python
# GET /api/cognitive/dashboard/
# Returns: radar data, concept heatmap, lag zones, velocity graph data, recall schedule
```

#### Phase 4 Outcome
A dashboard no edtech platform has ever built. This is your demo screenshot, your investor slide, your landing page hero.

---

### Phase 5 — AI Acceleration Recommendations
**Duration: Week 9–10 | Effort: Medium | Risk: Low**

#### Goal
Make the platform proactive. Based on the cognitive profile, Gemini generates actionable, specific strategies. The platform tells users not just what they got wrong — but what to do about it, and when.

#### What to Build

**Weekly Cognitive Brief (Gemini-generated):**

```python
class AccelerationRecommendationService:
    def generate_weekly_brief(self, user):
        profile = CognitiveProfile.objects.get(user=user)
        lag_zones = ConceptCognitiveScore.objects.filter(
            user=user,
            lag_severity__in=['medium', 'high']
        ).select_related('concept')[:5]

        prompt = f"""
You are a personal learning coach. Based on this learner's cognitive profile:

Comprehension speed: {profile.comprehension_speed}/100
Retention strength: {profile.retention_strength}/100
Top lag zones: {[f"{l.concept.title} ({l.lag_type})" for l in lag_zones]}
Current streak: {profile.current_streak} days
Best focus window (from Study Room): {profile.best_focus_window or 'unknown'}

Generate a personalized 3-point weekly learning brief. Be specific and actionable.
Format as JSON: {{"brief_title": "...", "points": ["...", "...", "..."], "focus_concept": "..."}}
"""
        response = self.model.generate_content(prompt)
        # Store and return...
```

**Lag-specific auto-interventions:**

```python
LAG_INTERVENTIONS = {
    'working_memory': lambda concept: generate_breakdown(concept),     # split into atoms
    'abstract_reasoning': lambda concept: generate_analogy(concept),   # real-world analogy
    'retention': lambda concept: escalate_recall(concept),             # cut SM-2 interval
    'attention': lambda concept: suggest_pomodoro(concept),            # shorter sessions
    'transfer': lambda concept: generate_lab_exercise(concept),        # Practice Lab
}

def generate_analogy(concept):
    """Gemini generates a real-world analogy for abstract concepts."""
    prompt = f"""
The learner understands examples of "{concept.title}" but fails theoretical questions.
Generate a clear, memorable real-world analogy that explains the underlying mechanism.
Keep it to 3-4 sentences. Be creative but accurate.
"""
    # ...
```

**Optimal study time detection:**

```python
def detect_best_focus_window(user):
    """
    Cross Study Room sessions with assessment scores.
    Find the time-of-day correlating with highest comprehension.
    """
    sessions = StudySession.objects.filter(user=user).values(
        'started_at', 'focus_percentage'
    )
    scores = AssessmentResult.objects.filter(user=user).values(
        'completed_at', 'score'
    )
    # Group by hour-of-day, correlate focus % and score
    # Return the hour window with highest combined metric
```

#### Phase 5 Outcome
The platform is genuinely proactive. It doesn't wait for the user to ask what to do — it tells them. Weekly briefs, lag-specific interventions, optimal time recommendations. This is the product that justifies the "train your brain like AI" positioning.

---

## 7. New Database Models

```python
# Add to backend/api/models.py

class CognitiveBehaviorLog(models.Model):
    """Raw behavioral events from the learning session. The input data layer."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=50)
    # VIDEO_REPLAY, VIDEO_PAUSE, NOTES_DWELL, QUIZ_ANSWER, QUIZ_CHANGE, QUIZ_ABANDON
    metadata = models.JSONField()
    timestamp = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=['user', 'concept'])]


class ConceptCognitiveScore(models.Model):
    """Gemini-generated cognitive score per user per concept."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE)
    comprehension_speed = models.IntegerField()          # 0-100
    retention_risk = models.CharField(max_length=10)    # low/medium/high
    reasoning_depth = models.CharField(max_length=20)   # surface/conceptual/transferable
    confidence_stability = models.IntegerField()         # 0-100
    lag_type = models.CharField(max_length=30)           # working_memory/abstract/retention/attention/transfer/none
    lag_severity = models.CharField(max_length=10)       # low/medium/high/none
    recommended_action = models.TextField()
    ai_explanation = models.TextField()
    raw_signals = models.JSONField()
    assessed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'concept')


class RecallSession(models.Model):
    """Scheduled spaced repetition recall session."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE)
    scheduled_date = models.DateField()
    repetition_number = models.IntegerField(default=0)
    score = models.FloatField(null=True, blank=True)     # score when completed
    retention_delta = models.FloatField(null=True, blank=True)  # vs. original score
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)


class CognitiveProfile(models.Model):
    """Aggregate cognitive model for a user — updated after each concept score."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    comprehension_speed = models.FloatField(default=0)
    retention_strength = models.FloatField(default=0)
    reasoning_depth_score = models.FloatField(default=0)
    attention_consistency = models.FloatField(default=0)
    confidence_stability = models.FloatField(default=0)
    dominant_lag_type = models.CharField(max_length=30, blank=True)
    best_focus_window = models.CharField(max_length=20, blank=True)  # e.g. "09:00-11:00"
    total_concepts_scored = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    @property
    def overall_cognitive_index(self):
        """Weighted average across all five dimensions."""
        weights = {
            'comprehension': 0.25,
            'retention': 0.30,  # weighted highest — most predictive of real learning
            'reasoning': 0.20,
            'attention': 0.15,
            'confidence': 0.10,
        }
        return round(
            self.comprehension_speed * weights['comprehension'] +
            self.retention_strength * weights['retention'] +
            self.reasoning_depth_score * weights['reasoning'] +
            self.attention_consistency * weights['attention'] +
            self.confidence_stability * weights['confidence']
        )
```

---

## 8. New API Endpoints

Add to `backend/api/urls.py`:

| Method | Endpoint                                        | Description                                          |
|--------|-------------------------------------------------|------------------------------------------------------|
| `POST` | `/api/cognitive/signals/`                       | Batch receive behavioral events from frontend        |
| `POST` | `/api/concepts/{id}/evaluate-explanation/`      | Gemini evaluates user's free-text explanation        |
| `GET`  | `/api/cognitive/dashboard/`                     | Full cognitive dashboard data (all sections)         |
| `GET`  | `/api/cognitive/profile/`                       | User's aggregate CognitiveProfile                    |
| `GET`  | `/api/cognitive/lag-zones/`                     | All concepts with active lag classifications         |
| `GET`  | `/api/cognitive/velocity/`                      | Learning velocity time series data                   |
| `GET`  | `/api/cognitive/recall-schedule/`               | Upcoming recall sessions for the user                |
| `POST` | `/api/cognitive/recall/{session_id}/complete/`  | Submit recall quiz, update SM-2 schedule             |
| `GET`  | `/api/cognitive/weekly-brief/`                  | Gemini-generated weekly acceleration recommendations |

---

## 9. Frontend — New Pages & Components

### New Pages

| Route         | File                                 | Purpose                                          |
|---------------|--------------------------------------|--------------------------------------------------|
| `/cognitive`  | `src/pages/CognitiveDashboard.jsx`   | Main cognitive intelligence dashboard            |

### New Components

| File                                              | Purpose                                          |
|---------------------------------------------------|--------------------------------------------------|
| `src/components/cognitive/ConceptHeatmap.jsx`     | Color-coded grid of all concepts by lag severity |
| `src/components/cognitive/CognitiveRadar.jsx`     | Five-dimension Recharts RadarChart               |
| `src/components/cognitive/LagReport.jsx`          | List of lag zones with badges and recommendations|
| `src/components/cognitive/VelocityGraph.jsx`      | Learning speed over time — Recharts LineChart    |
| `src/components/cognitive/RetentionDecay.jsx`     | Per-concept recall score timeline                |
| `src/components/cognitive/WeeklyBrief.jsx`        | Gemini weekly acceleration recommendations       |
| `src/components/cognitive/ExplanationEvaluator.jsx` | Free-text input + Gemini evaluation in Learn.jsx |
| `src/lib/cognitiveSignals.js`                     | Signal collector utility — used in Learn.jsx     |

### Sidebar Navigation Addition

Add to `DashboardLayout.jsx` sidebar:

```jsx
{ path: '/cognitive', label: 'Brain Map', icon: Brain }
// Import Brain from lucide-react
```

---

## 10. Gemini Prompt Engineering

### Principles for All Cognitive Prompts

1. **Always request JSON output.** Specify the exact schema. Validate before storing.
2. **Give Gemini interpretive context.** Signal values alone are meaningless — include thresholds and what they indicate.
3. **Constrain the output vocabulary.** Use enum-style fields (e.g., `"low|medium|high"`) to prevent hallucinated values.
4. **Separate scoring from recommendation.** Two concerns — keep them in separate fields.
5. **Add a fallback parser.** If Gemini returns text instead of JSON, extract with regex before failing.

### Explanation Evaluator Prompt

```python
EXPLANATION_EVAL_PROMPT = """
The learner was taught this concept:
Title: {concept_title}
Key content: {concept_notes_excerpt}

They explained it as:
"{user_explanation}"

Evaluate their explanation on three dimensions:
1. Accuracy — does it correctly describe the concept?
2. Depth — surface understanding or conceptual understanding?
3. Transfer — did they use a novel analogy or application?

Return ONLY valid JSON:
{{
  "depth_score": <1-10 integer>,
  "accuracy_score": <1-10 integer>,
  "transfer_score": <1-10 integer>,
  "feedback": "<2-sentence specific, encouraging feedback>",
  "missing_gaps": ["<gap 1>", "<gap 2>"],
  "reasoning_level": "<surface|conceptual|transferable>"
}}
"""
```

### Weekly Brief Prompt

```python
WEEKLY_BRIEF_PROMPT = """
You are a personal learning coach for a student with this profile:

Comprehension speed: {comprehension_speed}/100
Retention strength: {retention_strength}/100
Active lag zones: {lag_summary}
Days streak: {streak}
Best study time: {best_window}
Concepts completed this week: {weekly_completions}

Write a brief, specific, motivating 3-point weekly learning plan.
Each point must be actionable today — not vague advice.

Return ONLY valid JSON:
{{
  "brief_title": "<encouraging 5-7 word title>",
  "points": [
    "<specific action 1>",
    "<specific action 2>",
    "<specific action 3>"
  ],
  "focus_concept": "<the one concept to prioritize this week>"
}}
"""
```

---

## 11. Marketing Pitch Script

### One-Liner (for social, cards, bios)

> *SkillMeter AI builds a cognitive model of how you learn — then uses it to train your brain the same way we train AI models.*

### Elevator Pitch (60 seconds)

> Every edtech platform tracks whether you finished the course. None of them know if your brain actually understood it.
>
> SkillMeter AI is different. Every time you study a concept, we collect behavioral signals — how often you replayed the video, how long you paused, how fast you answered the quiz, how many times you changed your answer. We pass those signals to AI, which classifies exactly where your understanding breaks down — and why.
>
> Then we run a retraining loop. Just like gradient descent in machine learning — identify where the model failed, target those exact weights, retrain until it generalizes. We do the same for your brain. Spaced recall sessions. Targeted analogies. Concept breakdowns. Practice exercises that target your specific lag type.
>
> The result is a Cognitive Dashboard — a live map of how your brain processes every concept you've studied. Not a score. A model.
>
> We're building the first platform where completing a course proves mastery — not just attendance.

### Investor Pitch (key slides structure)

1. **The problem** — 600M+ online learners, 94% non-completion, zero platforms model the learner's cognition
2. **The analogy** — AI training loop vs. human learning loop (side-by-side visual)
3. **The product** — Cognitive Dashboard screenshot, behavioral signal flow diagram
4. **The science** — spaced repetition efficacy data, cognitive load theory, retrieval practice research
5. **The differentiation** — feature matrix vs. Coursera / Duolingo / Khan Academy
6. **The moat** — behavioral data compounds over time; the more users learn, the better the models
7. **The market** — $350B edtech, 600M learners, enterprise L&D is $350B additional
8. **The team + traction** — current users, completion rates, retention data

---

## 12. Strategic Directions

These are the author's genuine recommendations, written for clarity and not for comfort.

### Do These First

**Instrument before you visualize.** The single most common mistake in building analytics products is building the dashboard before the data pipeline. An empty cognitive dashboard with placeholder zeros is embarrassing in a demo and demoralizing to build. Ship the behavioral signal collection (Phase 1) silently. Collect two weeks of real data. Then build the visualization against real user data — it will be infinitely more compelling.

**Name things accurately from day one.** Call it a "Learning Profile," not a "Brain Score." Call it "retention risk," not "memory weakness." This is not timidity — it is precision. Users trust precise language. Investors trust founders who understand the boundaries of their claims.

**Prioritize the recall engine.** Of all five phases, the spaced repetition engine (Phase 3) has the highest scientific backing, the highest user impact, and the clearest competitive differentiation. Duolingo does spaced repetition but only for language vocabulary. No professional skills platform does it. This is your most defensible feature.

### Avoid These

**Do not call it a "brain assessment."** This language implies clinical validity you do not have. It will invite comparisons to psychometric tools (IQ tests, neurological assessments) that you cannot win. "Cognitive learning profile" or "learning intelligence model" is accurate and still compelling.

**Do not build all five phases in parallel.** The phases are sequenced for dependency reasons. Phase 2 (scoring) requires Phase 1 (signals). Phase 4 (dashboard) requires Phase 2 (data). Shortcuts here produce beautiful UI showing wrong numbers, which is worse than no UI.

**Do not outsource the prompt engineering.** The Gemini prompts in Phase 2 are the core intelligence of the product. They need to be owned, iterated, and tested by the team building the product. Treating them as an afterthought produces generic, unreliable outputs that undermine the entire value proposition.

### The Long Game

The cognitive engine you are building does something subtle and important: it generates proprietary user data. Every behavioral log, every lag classification, every recall score is data that competitors cannot access. As you accumulate this data at scale, two things happen:

First, you can train your own fine-tuned models that outperform off-the-shelf Gemini prompts for learning assessment — reducing costs and improving quality simultaneously.

Second, you build a longitudinal picture of learning patterns that has genuine research value. Partnerships with universities, corporate L&D departments, and educational psychologists become possible. The platform becomes not just a product but an infrastructure layer for learning science.

This is the version of SkillMeter AI that is genuinely hard to replicate. Not because the features are complex, but because the data is irreplaceable.

---

*SkillMeter AI Implementation Plan v1.0*
*Prepared for internal development and investor documentation*
*Status: Active development — Phase 1 ready to begin*
