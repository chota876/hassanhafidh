# Hassan Khamis Hafidh Secondary School — Results System

Flask + PostgreSQL application designed for deployment on Render with Neon PostgreSQL.

## Features
- Admin login, student management, examination setup and Excel `.xlsx` import.
- Automatic subject grade and grade-point calculation for Forms II/IV (NECTA FTNA/CSEE ranges) and Form VI (ACSEE ranges).
- Student self-registration matched against the school's student register; student sees only their own published results.
- PDF academic report generation.
- Admin username/password change.
- Responsive blue-and-white interface.

## Local run
1. Install Python 3.11+.
2. `python -m venv .venv` then activate it.
3. `pip install -r requirements.txt`
4. Set `SECRET_KEY` and (optionally) `DATABASE_URL`.
5. `python app.py`
6. Open `http://127.0.0.1:5000`.

Without `DATABASE_URL`, local development uses SQLite. First run creates the database and an initial admin account. Default credentials are `admin` / `1234`; change the password immediately in Admin > Settings. On Render, set `ADMIN_PASSWORD` to a strong initial password before the first deployment. Do not leave `1234` on a public server.

## Excel format
Use `.xlsx` with these exact first two headings: `Exam No`, `Student Name`. Every other column is treated as a subject column (e.g. `BIO`, `CHEM`, `PHY`). Marks must be 0–100. A ready-to-use Excel sample is in `static/results_template.xlsx`; a CSV layout example is also included.

## Deploy on Render + Neon
1. Create a Neon project and copy its PostgreSQL connection string (use pooled connection string if desired).
2. Create a GitHub repository and upload the contents of this folder.
3. In Render, choose **New > Web Service**, connect the repository, choose Python runtime.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Add environment variables:
   - `DATABASE_URL` = Neon connection string (Render should receive the full `postgresql://...` string).
   - `SECRET_KEY` = long random secret.
   - `ADMIN_USERNAME` = `admin`
   - `ADMIN_PASSWORD` = a strong password (minimum 8 characters is recommended).
7. Deploy. Visit `/health` to check service availability.

A `render.yaml` blueprint is also included. Do not commit secrets or `.env` files to GitHub.

## NECTA grading note — read before official use
Subject grade ranges and grade weights in this project follow NECTA's published Total Point Grading System notice:
- FTNA/Form II and CSEE/Form IV: A 75–100 (1), B 65–74 (2), C 45–64 (3), D 30–44 (4), F 0–29 (5).
- ACSEE/Form VI: A 80–100 (1), B 70–79 (2), C 60–69 (3), D 50–59 (4), E 40–49 (5), S 35–39 (6), F 0–34 (7).
- Division point bands: FTNA/CSEE I 7–17, II 18–21, III 22–25, IV 26–33, 0 34–35; ACSEE I 3–9, II 10–12, III 13–17, IV 18–19, 0 20–21.
- The official notice describes the minimum subject counts (7 for Form II/IV; 3 combination subjects for Form VI) and CA:FE ratio of 30:70 for CSEE and ACSEE. This starter application grades uploaded marks directly and does not yet combine separate CA and final-exam components. Its division helper sums the best required subject points from the uploaded results as a provisional calculation. Validate subject eligibility, subject selection, CA/FE weighting, and any latest NECTA circulars with the school's examination officer before publishing results as official national-exam equivalents.
- Forms I, III and V are internal school assessment classes. This project applies the nearest relevant subject grade scale for the class level but does not assign a NECTA national division to those forms.

Official source: https://necta.go.tz/files/bango%20viwango%20Division.pdf
