# PIRIS — Privacy Investigation & Risk Intelligence System

**Tagline:** *Know what happens to your data.*

PIRIS is a two-layer live website privacy investigation platform:
1. **Layer A (Privacy Policy AI Audit)**: Discovers and extracts the site's privacy policy (BeautifulSoup / `pypdf`) and analyzes declared data collection, sharing, retention, and user rights using the **Gemini API** with verbatim excerpts.
2. **Layer B (Technical Browser Telemetry)**: Launches an isolated **Playwright** Chromium session to inspect cookies, `localStorage`/`sessionStorage`, third-party requests, tracker domains, fingerprinting APIs, and consent behaviour (Reject vs. Accept).
3. **Evidence Correlation & Transparent Scoring**: Computes deterministic 0–100 scores (Overall Privacy Risk, Tracking Intensity, Privacy Transparency) and flags Agreements, Discrepancies, Missing Disclosures, and Inconclusive findings.

---

## Local Development

### 1. Backend (FastAPI + Playwright)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # Add your GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Next.js + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

---

## Public Cloud Deployment (Free Tier)

Because Playwright requires a real Chromium binary, it runs in a Docker container on **Render** (or **Railway** / **Koyeb**), while the Next.js frontend deploys on **Vercel** or **Netlify**.

### Step 1: Deploy Backend on Render (Free Docker Blueprint)
1. Push this repository to GitHub.
2. Go to [render.com](https://render.com) → **New** → **Blueprint** → select your GitHub repo (`render.yaml` is already configured).
3. Set the `GEMINI_API_KEY` environment variable when prompted.
4. Copy your live backend URL (e.g. `https://piris-backend.onrender.com`).

### Step 2: Deploy Frontend on Vercel or Netlify
1. Go to [vercel.com](https://vercel.com) (or [netlify.com](https://netlify.com)) → **Add New Project** → select your GitHub repo.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL` = `https://piris-backend.onrender.com` (your Render URL, no trailing slash).
4. Click **Deploy** and share the resulting public URL!
