# MWONGOZO WA KUWEKA MFUMO MTANDAONI (RENDER + NEON)

## A. Tengeneza database ya Neon
1. Fungua https://neon.tech/ na jisajili/ingia.
2. Bonyeza **Create project**; ipe jina `hkh-school-results`.
3. Chagua region iliyo karibu na watumiaji wako.
4. Fungua **Dashboard > Connection Details** na uchague connection string ya PostgreSQL.
5. Nakili connection string. Iweke sehemu salama; usiweke kwenye GitHub wala kuituma kwenye chat.

## B. Weka project GitHub
1. Pakua na fungua ZIP hii kwenye computer.
2. Fungua https://github.com/ na tengeneza repository mpya, mfano `hkh-school-results`.
3. Upload mafaili yote yaliyomo ndani ya folder `hkh_results_system` (usi-upload folder ya nje pekee).
4. Hakikisha `requirements.txt`, `app.py`, `render.yaml`, `templates/` na `static/` zipo kwenye root ya repository.

## C. Deploy kwenye Render
1. Fungua https://render.com/ na ingia.
2. Chagua **New + > Web Service**.
3. Unganisha GitHub na uchague repository `hkh-school-results`.
4. Runtime: **Python**.
5. Build Command: `pip install -r requirements.txt`.
6. Start Command: `gunicorn app:app`.
7. Kwenye **Environment Variables**, ongeza:
   - `DATABASE_URL` = Neon PostgreSQL connection string.
   - `SECRET_KEY` = tengeneza secret ndefu na ya kipekee.
   - `ADMIN_USERNAME` = `admin`.
   - `ADMIN_PASSWORD` = `1234` kwa akaunti ya mwanzo uliyoomba; badilisha mara moja baada ya kuingia. Kwa usalama zaidi, weka password imara hapa badala ya 1234.
8. Bonyeza **Create Web Service** na subiri deployment ikamilike.
9. Fungua URL ya Render; ongeza `/health` mwisho kuthibitisha kuwa app inajibu.

## D. Kuingia na kuanza kutumia
- Admin username: `admin`
- Admin password: `1234` (ikiwa umeweka hivyo kwenye `ADMIN_PASSWORD`).
- Badilisha password kupitia **Admin > Settings** kabla ya kuingiza taarifa halisi za wanafunzi.
- Admin atengeneze examination kwanza, kisha apakie Excel ya matokeo.
- Pakua template ya Excel kupitia ukurasa wa Import Results. Usibadilishe majina ya columns `Exam No` na `Student Name`.
- Kagua matokeo yote kabla ya kubonyeza **Publish results**.
- Mwanafunzi ajisajili kwa jina na namba ya mtihani iliyoandikwa kwenye rejista ya shule; username yake ya kuingia ni namba ya mtihani.

## Tahadhari muhimu
- Usitume Neon connection string, password, au `SECRET_KEY` kwa mtu mwingine.
- Hifadhi nakala rudufu (backup) ya database mara kwa mara.
- Mfumo huu ni toleo la mwanzo linalofanya kazi kwa uingizaji wa Excel na ripoti. Kabla ya kutumia division kama matokeo rasmi, hakiki kanuni za CA/FE, uchaguzi wa masomo na tahasusi na mwongozo wa sasa wa NECTA. Maelezo yapo kwenye `README.md`.
