# VORA – AI Powered Startup Validation Platform

> **Final Year BE Major Project** · Multi-Agent AI · LangGraph · FastAPI · Next.js

VORA validates startup ideas using a coordinated pipeline of **9 specialized AI agents** powered by **Google Gemini 1.5 Pro**, producing a professional investor-ready report with real-time streaming, charts, PDF export, and shareable links. All agents use **live real-world data** from DuckDuckGo, Wikipedia, World Bank, Hacker News, and Tavily.

---

## 🚀 Features

- **9 Specialized AI Agents** — Market, Competitor, SWOT, Persona, Revenue, Risk, Refinement, Funding & Scoring
- **Real-World Data** — Live queries to DuckDuckGo, Wikipedia, World Bank, Hacker News & Tavily
- **Gemini 1.5 Pro** — Powers all 9 agents for deep analysis
- **Real-time Streaming** — Watch agents think live via WebSockets
- **RAG Pipeline** — JSON-based market knowledge base (no C++ required)
- **Viability Score** — 0–100 animated gauge with per-dimension breakdown
- **PDF Export** — Branded investor-ready report
- **Shareable Links** — Public report URL with slug
- **Auth** — JWT-based Auth (Email + optional Google OAuth)

---

## 📁 Project Structure

```
MAJOR/
├── backend/                # FastAPI + LangGraph backend
│   ├── agents/             # 9 AI agents (agents.py, graph.py)
│   ├── api/                # REST & WebSocket endpoints
│   ├── database/           # MongoDB Atlas (Motor async)
│   ├── models/             # Pydantic schemas & state
│   ├── prompts/            # Agent prompt templates
│   ├── rag/                # Knowledge base ingestion & retrieval
│   ├── services/           # Business logic
│   ├── utils/              # Real-world data collectors, JWT, streaming
│   ├── config.py           # Centralised settings (pydantic-settings)
│   ├── main.py             # FastAPI entrypoint
│   ├── requirements.txt
│   └── .env                # ← your real keys go here (copy from .env.example)
├── frontend/               # Next.js 14 frontend
│   ├── src/
│   ├── .env.local          # ← frontend env vars
│   └── package.json
└── README.md
```

---

## ⚙️ Setup & Running

### Prerequisites

- Python **3.11+**
- Node.js **18+**
- MongoDB Atlas account (free tier works)
- Google Gemini API key → https://aistudio.google.com/app/apikey
- Tavily API key (optional but recommended) → https://tavily.com

---

### 1 — Backend

```bash
# From the project root
cd backend

# Create & activate virtual environment (Windows)
python -m venv venv
venv\Scripts\activate

# Install dependencies (includes google-generativeai, langchain-google-genai, langgraph)
pip install -r requirements.txt

# Copy example env and fill in your keys
copy .env.example .env
```

Edit `backend/.env` and set at minimum:

```ini
GOOGLE_API_KEY=<your-gemini-api-key>
TAVILY_API_KEY=<your-tavily-api-key>          # optional but recommended
MONGODB_URI=<your-mongodb-atlas-uri>
MONGODB_DB_NAME=VORA
JWT_SECRET=<any-long-random-string>
```

Then start the server:

```bash
# Run backend on port 8000
.\venv\Scripts\python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at:
- [**API**](http://localhost:8000)
- [**Swagger Docs**](http://localhost:8000/docs)
- [**Health check**](http://localhost:8000/health)

---

### 2 — Frontend

```bash
# From the project root
cd frontend

# Install dependencies
npm install

# Copy example env (values are pre-filled for local dev)
copy .env.local.example .env.local
```

`frontend/.env.local` should contain:

```ini
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

Then start the dev server:

```bash
npm run dev
# App runs on http://localhost:3000
# If port 3000 is busy: npm run dev -- --port 3001
```

---

## 🔑 Required API Keys

| Key | Required? | Where to Get |
|---|---|---|
| `GOOGLE_API_KEY` | ✅ Yes | https://aistudio.google.com/app/apikey |
| `MONGODB_URI` | ✅ Yes | https://cloud.mongodb.com → Clusters → Connect |
| `MONGODB_DB_NAME` | ✅ Yes | Your chosen database name (e.g. `VORA`) |
| `JWT_SECRET` | ✅ Yes | Any long random string |
| `TAVILY_API_KEY` | ⚡ Recommended | https://tavily.com (free tier available) |
| `GOOGLE_CLIENT_ID` | ❌ Optional | https://console.cloud.google.com (for Google OAuth) |

> **Note:** All agents degrade gracefully if Tavily is missing — they fall back to DuckDuckGo + Wikipedia.

---

## 🗄️ Database Setup (MongoDB Atlas)

1. Create a free cluster at https://cloud.mongodb.com

2. Under **Database Access**, create a user with **Read & Write** permissions.

3. Under **Network Access**, add your IP (or `0.0.0.0/0` for development).

4. Click **Connect → Drivers**, copy the connection string and paste it as `MONGODB_URI` in `backend/.env`.

5. Collections (`users`, `projects`, `reports`, `share_links`) are **created automatically** on first use — no migrations needed.

---

## 🧠 Architecture

```
User Input (Startup Name, Idea, Industry, Country)
    ↓
FastAPI  POST /api/validate
    ↓
LangGraph Orchestrator
    ↓ — parallel execution —
┌──────────────────────────────────────────────────┐
│  Agent 1      │  Agent 2     │  Agent 3          │
│  Market Intel │  Competitor  │  SWOT Analysis    │
│  (DuckDuckGo  │  Intel       │  (Regulatory +    │
│  Wikipedia    │  (DDG + HN   │   Trend data)     │
│  World Bank)  │   + Tavily)  │                   │
├──────────────────────────────────────────────────┤
│  Agent 4      │  Agent 5     │  Agent 6          │
│  Customer     │  Revenue     │  Risk Assessment  │
│  Personas     │  Models      │  (World Bank +    │
│  (Demo data)  │  (Benchmarks)│   Regulatory)     │
└──────────────────────────────────────────────────┘
    ↓ — synthesis —
┌──────────────────────────────────────────────────┐
│  Agent 7          │  Agent 8          │  Agent 9 │
│  Idea Refinement  │  Funding Intel    │  Viability│
│  (Case studies)   │  (VC landscape)   │  Scoring  │
└──────────────────────────────────────────────────┘
    ↓
MongoDB Atlas (persist) + WebSocket (stream) + PDF
```

All agents call **Gemini 1.5 Pro** via `google-generativeai` for LLM reasoning.

---

## 📦 Tech Stack

| Layer | Tech |
|---|---|
| Frontend | Next.js 14, TypeScript, TailwindCSS, shadcn/ui, Framer Motion, Recharts |
| Backend | FastAPI, Python 3.11, LangGraph, LangChain |
| AI / LLM | **Google Gemini 1.5 Pro** (`google-generativeai`, `langchain-google-genai`) |
| Real-World Data | DuckDuckGo Search, Wikipedia API, World Bank API, Hacker News, Tavily |
| RAG | JSON-based knowledge base (faiss_db) |
| Database | MongoDB Atlas (Motor async driver) |
| Cache | Redis (optional) |
| PDF | ReportLab |
| Auth | JWT (`python-jose`) |

---

## 🎓 Academic Context

Built as a Final Year BE (Computer Engineering) Major Project demonstrating:
- Multi-agent AI system design with LangGraph
- Real-world data integration (no mock data)
- Real-time streaming architectures (WebSockets)
- RAG (Retrieval-Augmented Generation)
- Full-stack production-quality development