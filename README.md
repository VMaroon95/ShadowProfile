# 👁️ ShadowProfile Elite

**Privacy-First Adversarial Audit Platform**

See what AI can infer about you from your public data — then fight back.

## What It Does

Enter a public profile URL. ShadowProfile runs a 3-agent adversarial pipeline — entirely on your machine:

1. **🕵️ The Harvester** — Extracts deep metadata via Playwright (post frequency, technical vocabulary density, software versions mentioned)
2. **🧠 The Profiler** — Uses local Llama 3 (via Ollama) to classify you into Commercial Archetypes and score your exposure across 4 dimensions
3. **🎯 The Adversary** — Simulates a spear-phishing attack using only your public data, proving how vulnerable you are

### Output

- **Exposure Score** — Multi-dimensional risk assessment (Professional, Financial, Political, Psychological)
- **3D Data Cloud** — Interactive Three.js visualization of your data footprint, color-coded by risk
- **Commercial Archetypes** — Which 3 targeting categories you fit (e.g., "High-Value Target", "Data Oversharer")
- **Spear-Phishing Demo** — A "perfect" scam email crafted from your public data (blurred by default)
- **LLM Poisoning Toolkit** — Generate countermeasures that break AI scrapers (synonym swap, stealth characters, sentiment neutralization)

## Tech Stack

| Layer | Tech |
|-------|------|
| Backend | FastAPI, Playwright, ChromaDB, SQLite, Ollama (Llama 3.2) |
| Frontend | Next.js 14, Three.js (@react-three/fiber), Recharts, Tailwind CSS |
| AI | Local LLM via Ollama — zero cloud, zero telemetry |
| Design | Glassmorphism dark theme, cyan (#00D4FF) accent |

## Quick Start

### Prerequisites
- Node.js 18+
- Python 3.10+
- [Ollama](https://ollama.ai) with `llama3.2` model

```bash
# Install Ollama + model
brew install ollama
brew services start ollama
ollama pull llama3.2

# Clone and setup
git clone https://github.com/VMaroon95/ShadowProfile.git
cd ShadowProfile
npm run setup    # installs backend venv, pip deps, playwright, frontend npm

# Run everything
npm run dev      # launches backend (port 8000) + frontend (port 3000)
```

Open `http://localhost:3000` and paste a URL.

## Privacy

- **Zero telemetry** — no analytics, no tracking, no external API calls
- **100% local** — Ollama runs on your machine, ChromaDB stores locally, SQLite is the database
- **No data leaves your network** — except the Playwright request to scrape the target URL

## Architecture

```
┌─────────────────────────────────────────────┐
│ Frontend (Next.js :3000)                     │
│ ┌──────────┐ ┌──────────┐ ┌───────────────┐│
│ │ DataCloud│ │RadarChart│ │PhishingDemo   ││
│ │ Three.js │ │Recharts  │ │Blur/Reveal    ││
│ └──────────┘ └──────────┘ └───────────────┘│
│ ┌──────────┐ ┌──────────┐ ┌───────────────┐│
│ │Exposure  │ │RiskReport│ │PoisonToolkit  ││
│ │Score     │ │Archetypes│ │Countermeasures││
│ └──────────┘ └──────────┘ └───────────────┘│
└──────────────────┬──────────────────────────┘
                   │ REST API
┌──────────────────▼──────────────────────────┐
│ Backend (FastAPI :8000)                      │
│                                              │
│ Agent A: Harvester (Playwright)              │
│    ↓                                         │
│ Agent B: Profiler (Ollama → Llama 3.2)       │
│    ↓                                         │
│ Agent C: Adversary (Ollama → Phishing Sim)   │
│                                              │
│ ┌──────────┐ ┌──────────┐ ┌───────────────┐│
│ │ChromaDB  │ │ SQLite   │ │ Poisoning     ││
│ │Vectors   │ │ Scans    │ │ Engine        ││
│ └──────────┘ └──────────┘ └───────────────┘│
└─────────────────────────────────────────────┘
```

## Part of meda-claw 🦞

ShadowProfile is part of the **meda-claw** AI Governance & Security Stack.

---

*Built by [Varun Meda](https://github.com/VMaroon95)*
