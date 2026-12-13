# Information Science Learning Hub

The project has a React/Vite student dashboard in `fronted/` and a Django REST API in `backend/`.

## Run locally on Windows

In one PowerShell terminal, start the API:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver
```

In a second terminal, start the frontend:

```powershell
Set-Location fronted
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). The frontend expects Django at `http://127.0.0.1:8000`.

## Configure for deployment

The local API URL is a development default. Before building the frontend for students, set `VITE_API_BASE_URL` to the HTTPS URL of the deployed Django API. You can copy `.env.example` to `.env.local` for local overrides; Vite reads this value at build time.

Configure the backend through environment variables rather than source edits:

- `DJANGO_DEBUG=false`
- `DJANGO_SECRET_KEY` to a unique, private production key
- `DJANGO_ALLOWED_HOSTS` to the API hostnames, separated by commas
- `DJANGO_CORS_ALLOWED_ORIGINS` to the exact HTTPS frontend origins, separated by commas
- `DJANGO_CSRF_TRUSTED_ORIGINS` to the exact HTTPS origins used for Django admin

Production mode requires a secret key, redirects HTTP to HTTPS, and marks session and CSRF cookies secure. Before inviting students, deploy with HTTPS, a persistent production database, backed-up media storage, and a tested recovery process; the default SQLite database and local media folder are for development.

Students can register or sign in from the dashboard. Course visits, resource opens, completed units, timed study sessions, flashcard reviews, and quiz scores are stored per account. The Progress page charts real activity by week or month. Flashcards, planner tasks, bookmarks, and contact messages are also saved to the signed-in student's account; contact messages are available to staff in Django admin.

Students can edit their profile and academic details, change their password, and save appearance, notification, accessibility, language, and study preferences from My Profile and Settings. Uploaded profile images are stored under the backend media directory. This app currently provides one active sign-in token per account; signing out revokes it.

Create an administrator from the `backend/` directory with `..\.venv\Scripts\python.exe manage.py createsuperuser`; staff can sign in to the administration view and manage units, resources, quiz questions, profiles, and student messages at `/admin/`.

To add or refresh the Year 2 Semester 1 study slides, practice questions, quizzes, and references based on the uploaded course notes, run from `backend/`:

```powershell
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py populate_year2_semester1_materials
```

The command is safe to rerun. It saves 10 written practice questions and 21 interactive multiple-choice questions for each Year 2 Semester 1 unit in Django admin. The written questions appear in the unit's **Practice Questions** section. Students can open its **Quizzes** section, select A-D answers, and submit to see green correct marks, red incorrect marks, and a score saved to their progress. Answers are hidden until submission.

The in-app study assistant provides interactive, topic-based study guidance locally. It does not call an external AI service.
