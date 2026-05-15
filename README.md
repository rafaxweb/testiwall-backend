# TestiWall Backend API

FastAPI backend for **TestiWall** — a micro-SaaS for collecting testimonials via shareable links and displaying them with an embeddable widget.

🌐 Landing page: https://testiwall-brasa.surge.sh

---

## Tech Stack

- **Framework:** FastAPI (Python)
- **Database:** PostgreSQL (Neon)
- **Auth:** JWT (python-jose) + bcrypt (passlib)
- **ORM:** SQLAlchemy 2.0
- **Hosting:** Render.com (Free tier)

---

## Deployment Guide

### 1. Neon PostgreSQL Setup

1. Sign up at [neon.tech](https://neon.tech) (free tier available)
2. Create a new project (e.g. `testiwall-db`)
3. Go to **Connection Settings** and copy the connection string, which looks like:
   ```
   postgresql://user:password@ep-xxx-xxx.region.aws.neon.tech/dbname?sslmode=require
   ```
4. Keep this connection string handy — you'll use it as `DATABASE_URL` in Render.

### 2. Render.com Setup

1. Push this repository to GitHub
2. Sign up at [render.com](https://render.com) (free tier)
3. Click **New → Web Service** and connect your GitHub repo
4. Configure:
   - **Name:** `testiwall-api`
   - **Region:** Oregon (or closest to your users)
   - **Branch:** `main`
   - **Build Command:** `pip install -r app/requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Plan:** Free
5. Add these **Environment Variables** (Settings → Environment):
   | Key            | Value                                      |
   |----------------|--------------------------------------------|
   | `DATABASE_URL` | Your Neon connection string from Step 1    |
   | `SECRET_KEY`   | A random 32+ char string (e.g. `openssl rand -hex 32`) |
6. Click **Create Web Service** — Render will build and deploy automatically.

### 3. Test the API

Once deployed (takes ~2 min), your API will be at `https://testiwall-api.onrender.com`.

#### Health Check
```bash
curl https://YOUR_RENDER_URL/health
```

#### Register a User
```bash
curl -X POST https://YOUR_RENDER_URL/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"secure123","wall_slug":"my-wall"}'
```

#### Login
```bash
curl -X POST https://YOUR_RENDER_URL/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"secure123"}'
```

Save the `access_token` from the response.

#### Submit a Testimonial (Public)
```bash
curl -X POST https://YOUR_RENDER_URL/api/wall/1/testimonial \
  -H "Content-Type: application/json" \
  -d '{"author_name":"Jane Doe","author_title":"CEO","content":"Amazing product!","rating":5}'
```

#### Approve a Testimonial (Auth Required)
```bash
curl -X POST https://YOUR_RENDER_URL/api/wall/1/testimonial/1/approve \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Get Approved Testimonials (Wall)
```bash
curl https://YOUR_RENDER_URL/api/wall/1
```

#### Widget (Embeddable HTML)
Open in browser:
```
https://YOUR_RENDER_URL/api/widget/1
```
Or embed via iframe:
```html
<iframe src="https://YOUR_RENDER_URL/api/widget/1" style="border:none;width:100%;max-width:600px;height:400px;"></iframe>
```

#### Widget Data (JSON)
```bash
curl https://YOUR_RENDER_URL/api/widget/1/data
```

#### Delete a Testimonial (Auth Required)
```bash
curl -X DELETE https://YOUR_RENDER_URL/api/wall/1/testimonial/1 \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## API Endpoints Summary

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/auth/register` | No | Create account |
| `POST` | `/api/auth/login` | No | Get JWT token |
| `GET`  | `/api/wall/{user_id}` | No | Get approved testimonials |
| `POST` | `/api/wall/{user_id}/testimonial` | No | Submit testimonial (pending) |
| `POST` | `/api/wall/{user_id}/testimonial/{id}/approve` | Yes | Approve testimonial |
| `DELETE` | `/api/wall/{user_id}/testimonial/{id}` | Yes | Delete testimonial |
| `GET`  | `/api/widget/{user_id}` | No | Embeddable HTML widget |
| `GET`  | `/api/widget/{user_id}/data` | No | Widget data (JSON) |
| `GET`  | `/health` | No | Health check |

---

## Local Development

```bash
# 1. Clone and create virtual env
cd testiwall-backend
python -m venv venv
source venv/bin/activate

# 2. Install deps
pip install -r app/requirements.txt

# 3. Set env vars
export DATABASE_URL="postgresql://user:pass@localhost:5432/testiwall"
export SECRET_KEY="dev-secret-key"

# 4. Run
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Project Structure

```
testiwall-backend/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes & app setup
│   ├── models.py        # SQLAlchemy models (User, Testimonial)
│   ├── database.py      # DB connection & session
│   ├── auth.py          # JWT + password hashing
│   └── requirements.txt # Python dependencies
├── render.yaml          # Render deployment config
└── README.md            # This file
```

---

## Security Notes

- Never commit `.env` files or expose `SECRET_KEY` / `DATABASE_URL`
- Rotate `SECRET_KEY` if compromised
- Free tier Neon DB sleeps after inactivity — first request after sleep takes ~30s
- Consider upgrading to Render paid plan for production SSL & faster response times
