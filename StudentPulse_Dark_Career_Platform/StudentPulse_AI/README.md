# StudentPulse — Career Learning & Skill Assessment Platform

StudentPulse is a Flask + SQLite learning platform for students who want to explore a career path, check their current knowledge, understand skill gaps and follow a guided study plan.

## Included career paths

1. Data Analyst
2. Python Developer
3. Java Developer
4. Web Developer
5. SQL Developer
6. Power BI Developer
7. Software Tester
8. Digital Marketing

## Working features

- Account registration and login with hashed passwords.
- Career pages with role overview, expected outcomes, core skills and a step-by-step roadmap.
- Career skill assessments with shuffled questions and shuffled answer choices.
- Assessment reports with score, topic-wise performance, weak areas and explanations for incorrect answers.
- Practice sessions with fresh random questions on each attempt.
- Study library containing 66 built-in guided lessons across the eight paths. Lessons include concept notes, a simple example and a self-practice activity.
- Lesson completion tracking saved to each student's account.
- Quiz history and progress reports.
- Optional Gemini-powered AI tutor (requires an API key).

## Run locally (Windows PowerShell)

Open PowerShell in the folder containing `app.py` and `requirements.txt`.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

If PowerShell blocks activation, run this once in that terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Optional AI tutor setup

The rest of the platform works without an AI key. To enable live AI answers, create a `.env` file in the project folder and add:

```env
SECRET_KEY=replace-with-a-long-random-secret
GEMINI_API_KEY=your-gemini-api-key
```

Restart the app after changing `.env`. Without a valid API key, the tutor displays a demo-mode message; it does not pretend to be live AI.

## Database and existing student data

The SQLite database is created automatically at `data/studentpulse.db` on first run. To keep an existing StudentPulse account and its old quiz history when moving to this updated project, copy your old `data/studentpulse.db` into the new project's `data` folder before starting the new app. The app creates the new lesson-progress table automatically and does not delete existing tables.

## Important note about assessment results

The assessment is a learning diagnostic based on the questions currently included in the project. It helps identify topics to revise; it is not a professional certification, hiring test or guarantee of job readiness. Students should also complete practical projects and expand their portfolio.

## Additional career tools
- Project Lab: guided project briefs with practical task checklists for each career path.
- Interview Prep: starter technical and role-based questions with answer points.
- Resume Builder: create and print a simple fresher resume preview (not stored on the server).
- Dark theme is the default across public pages and the signed-in workspace.
