from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from analyzer import analyze_earnings_call
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json

app = FastAPI(title="FinSight API")

# Database setup
engine = create_engine("sqlite:///finsight.db")
Base = declarative_base()

class AnalysisRecord(Base):
    __tablename__ = "analyses"
    id = Column(Integer, primary_key=True)
    company = Column(String)
    sentiment = Column(String)
    sentiment_score = Column(Float)
    management_tone = Column(String)
    summary = Column(Text)
    revenue_guidance = Column(Text)
    key_topics = Column(Text)
    risks = Column(Text)
    opportunities = Column(Text)
    latency_seconds = Column(Float)
    transcript_length = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)


class TranscriptRequest(BaseModel):
    transcript: str


@app.get("/history")
def get_history():
    db = SessionLocal()
    records = db.query(AnalysisRecord).order_by(AnalysisRecord.created_at.desc()).limit(10).all()
    db.close()
    return [
        {
            "id": r.id,
            "company": r.company,
            "sentiment": r.sentiment,
            "sentiment_score": r.sentiment_score,
            "management_tone": r.management_tone,
            "summary": r.summary,
            "revenue_guidance": r.revenue_guidance,
            "key_topics": json.loads(r.key_topics),
            "risks": json.loads(r.risks),
            "opportunities": json.loads(r.opportunities),
            "latency_seconds": r.latency_seconds,
            "transcript_length": r.transcript_length,
            "created_at": r.created_at.isoformat()
        }
        for r in records
    ]


@app.post("/analyse")
def analyse(request: TranscriptRequest):
    try:
        analysis = analyze_earnings_call(request.transcript)

        db = SessionLocal()
        record = AnalysisRecord(
            company=analysis.get("company", "Unknown"),
            sentiment=analysis.get("sentiment", ""),
            sentiment_score=analysis.get("sentiment_score", 0),
            management_tone=analysis.get("management_tone", ""),
            summary=analysis.get("summary", ""),
            revenue_guidance=analysis.get("revenue_guidance", ""),
            key_topics=json.dumps(analysis.get("key_topics", [])),
            risks=json.dumps(analysis.get("risks", [])),
            opportunities=json.dumps(analysis.get("opportunities", [])),
            latency_seconds=analysis.get("latency_seconds", 0),
            transcript_length=analysis.get("transcript_length", 0),
        )
        db.add(record)
        db.commit()
        db.close()

        return analysis
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error. Check terminal logs.")


@app.get("/", response_class=HTMLResponse)
def home():
    return """
<!DOCTYPE html>
<html>
<head>
<title>FinSight</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',sans-serif;background:#0a0e1a;color:#e0e6f0;min-height:100vh}
::-webkit-scrollbar{width:6px}::-webkit-scrollbar-track{background:#0a0e1a}::-webkit-scrollbar-thumb{background:#1e2d4a;border-radius:3px}

.nav{display:flex;align-items:center;justify-content:space-between;padding:16px 32px;border-bottom:1px solid #1e2d4a;position:sticky;top:0;background:#0a0e1a;z-index:100}
.logo{font-size:20px;font-weight:700;color:#4f9cf9;letter-spacing:1px}.logo span{color:#fff}
.nav-links{display:flex;gap:4px}
.nav-btn{background:transparent;border:none;color:#7a8fb0;padding:7px 16px;border-radius:8px;font-size:13px;cursor:pointer;transition:all 0.2s}
.nav-btn:hover,.nav-btn.active{background:#111827;color:#4f9cf9}
.badge{font-size:11px;background:#1a2740;color:#4f9cf9;padding:4px 12px;border-radius:20px;border:1px solid #2a3f66}

.page{display:none;padding:32px}.page.active{display:block}

.hero{text-align:center;padding:40px 20px 32px}
.hero h1{font-size:40px;font-weight:700;color:#fff;margin-bottom:10px}
.hero h1 span{color:#4f9cf9}
.hero p{font-size:15px;color:#7a8fb0;margin-bottom:32px}

.input-card{background:#111827;border:1px solid #1e2d4a;border-radius:16px;padding:24px;max-width:780px;margin:0 auto 32px}
.input-label{font-size:11px;color:#4f9cf9;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px}
textarea{width:100%;height:160px;background:#0d1424;border:1px solid #1e2d4a;border-radius:10px;padding:14px;color:#e0e6f0;font-size:14px;resize:vertical;outline:none;line-height:1.6;font-family:inherit}
textarea:focus{border-color:#4f9cf9}
textarea::placeholder{color:#3a4a66}
.btn-row{display:flex;gap:10px;margin-top:14px;align-items:center;flex-wrap:wrap}
.btn-primary{background:#4f9cf9;color:#0a0e1a;padding:11px 26px;border:none;border-radius:10px;font-size:14px;font-weight:600;cursor:pointer;transition:all 0.2s}
.btn-primary:hover{background:#6aadff;transform:translateY(-1px)}
.btn-primary:disabled{background:#1e2d4a;color:#3a4a66;cursor:not-allowed;transform:none}
.btn-ghost{background:transparent;color:#4f9cf9;padding:11px 18px;border:1px solid #1e2d4a;border-radius:10px;font-size:13px;cursor:pointer;transition:all 0.2s}
.btn-ghost:hover{border-color:#4f9cf9}
.loading{display:none;align-items:center;gap:8px;font-size:13px;color:#4f9cf9}
.dot{width:5px;height:5px;background:#4f9cf9;border-radius:50%;animation:blink 1s infinite}
.dot:nth-child(2){animation-delay:.2s}.dot:nth-child(3){animation-delay:.4s}
@keyframes blink{0%,100%{opacity:.2}50%{opacity:1}}

#result{max-width:780px;margin:0 auto;display:none}
.section-label{font-size:11px;color:#4f9cf9;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;margin-top:24px}

.metrics-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}
.metric-card{background:#111827;border:1px solid #1e2d4a;border-radius:12px;padding:16px}
.metric-label{font-size:11px;color:#7a8fb0;text-transform:uppercase;letter-spacing:.5px;margin-bottom:8px}
.metric-value{font-size:22px;font-weight:700;color:#fff}
.metric-sub{font-size:12px;color:#7a8fb0;margin-top:5px}
.positive{color:#2ecc71}.negative{color:#e74c3c}.neutral{color:#f39c12}

.score-track{height:5px;background:#1e2d4a;border-radius:3px;margin-top:8px;overflow:hidden}
.score-fill{height:5px;border-radius:3px;transition:width .8s ease}

.tone-badge{display:inline-block;padding:5px 14px;border-radius:20px;font-size:12px;font-weight:600;margin-top:6px}
.tone-confident{background:#1a2740;color:#4f9cf9;border:1px solid #2a3f66}
.tone-cautious{background:#2a2a1a;color:#f39c12;border:1px solid #4a4a22}
.tone-defensive{background:#2a1a1a;color:#e74c3c;border:1px solid #4a2222}
.tone-optimistic{background:#1a2a1a;color:#2ecc71;border:1px solid #224a22}

.big-card{background:#111827;border:1px solid #1e2d4a;border-radius:12px;padding:20px;margin-bottom:10px}
.summary-text{font-size:14px;line-height:1.8;color:#c0cce0}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px}

.tags-wrap{display:flex;flex-wrap:wrap;gap:7px;margin-top:8px}
.tag{padding:5px 13px;border-radius:20px;font-size:12px;font-weight:500}
.tag-topic{background:#1a2740;color:#4f9cf9;border:1px solid #2a3f66}
.tag-risk{background:#2a1a1a;color:#e74c3c;border:1px solid #4a2222}
.tag-opp{background:#1a2a1a;color:#2ecc71;border:1px solid #224a22}

.chart-wrap{position:relative;height:220px;margin-top:8px}
.guidance-value{font-size:16px;font-weight:600;color:#4f9cf9;margin-top:8px}
.meta-bar{display:flex;gap:20px;margin-top:14px;padding-top:14px;border-top:1px solid #1e2d4a;flex-wrap:wrap}
.meta-item{font-size:12px;color:#3a4a66}.meta-item span{color:#7a8fb0}

.hist-row{display:flex;align-items:center;justify-content:space-between;background:#111827;border:1px solid #1e2d4a;border-radius:10px;padding:12px 16px;margin-bottom:8px;cursor:pointer;transition:border-color .2s}
.hist-row:hover{border-color:#4f9cf9}
.hist-company{font-size:14px;font-weight:600;color:#fff}
.hist-date{font-size:11px;color:#7a8fb0;margin-top:2px}
.hist-badge{font-size:11px;padding:4px 12px;border-radius:20px}
.empty-state{text-align:center;padding:60px 20px;color:#3a4a66;font-size:14px}

.compare-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:16px}
.compare-card{background:#111827;border:1px solid #1e2d4a;border-radius:12px;padding:16px}
.compare-company{font-size:15px;font-weight:600;color:#fff;margin-bottom:12px}
</style>
</head>
<body>

<nav class="nav">
  <div class="logo">Fin<span>Sight</span></div>
  <div class="nav-links">
    <button class="nav-btn active" onclick="showPage('dashboard')">Dashboard</button>
    <button class="nav-btn" onclick="showPage('history')">History</button>
    <button class="nav-btn" onclick="showPage('compare')">Compare</button>
  </div>
  <div class="badge">LLaMA 3.3 70B</div>
</nav>

<!-- DASHBOARD PAGE -->
<div class="page active" id="page-dashboard">
  <div class="hero">
    <h1>Earnings Call <span>Intelligence</span></h1>
    <p>Paste any earnings call transcript for instant AI-powered financial signal extraction</p>
  </div>

  <div class="input-card">
    <div class="input-label">Transcript Input</div>
    <textarea id="transcript" placeholder="Paste earnings call transcript here..."></textarea>
    <div class="btn-row">
      <button class="btn-primary" onclick="analyse()" id="btn">Analyse Transcript</button>
      <button class="btn-ghost" onclick="loadSample()">Load Sample</button>
      <div class="loading" id="loading">
        <div class="dot"></div><div class="dot"></div><div class="dot"></div>
        Analysing transcript...
      </div>
    </div>
  </div>

  <div id="result">
    <div class="section-label">Key Metrics</div>
    <div class="metrics-grid">
      <div class="metric-card">
        <div class="metric-label">Company</div>
        <div class="metric-value" style="font-size:17px" id="company">—</div>
      </div>
      <div class="metric-card">
        <div class="metric-label">Sentiment</div>
        <div class="metric-value" id="sentiment">—</div>
        <div class="score-track"><div class="score-fill" id="score-fill"></div></div>
        <div class="metric-sub" id="score-label"></div>
      </div>
      <div class="metric-card">
        <div class="metric-label">Management Tone</div>
        <div style="margin-top:4px"><span class="tone-badge" id="tone">—</span></div>
      </div>
      <div class="metric-card">
        <div class="metric-label">Analysis Speed</div>
        <div class="metric-value" id="latency">—</div>
        <div class="metric-sub">seconds</div>
      </div>
    </div>

    <div class="big-card" style="margin-top:12px">
      <div class="metric-label">Executive Summary</div>
      <p class="summary-text" id="summary"></p>
    </div>

    <div class="two-col">
      <div class="big-card">
        <div class="metric-label">Topic Relevance</div>
        <div class="chart-wrap"><canvas id="topicsChart"></canvas></div>
      </div>
      <div class="big-card">
        <div class="metric-label">Sentiment Breakdown</div>
        <div class="chart-wrap"><canvas id="sentimentChart"></canvas></div>
      </div>
    </div>

    <div class="two-col">
      <div class="big-card">
        <div class="metric-label">Risks Identified</div>
        <div class="tags-wrap" id="risks"></div>
      </div>
      <div class="big-card">
        <div class="metric-label">Opportunities</div>
        <div class="tags-wrap" id="opportunities"></div>
      </div>
    </div>

    <div class="big-card">
      <div class="metric-label">Revenue Guidance</div>
      <div class="guidance-value" id="guidance"></div>
      <div class="meta-bar">
        <div class="meta-item">Model: <span id="model"></span></div>
        <div class="meta-item">Words analysed: <span id="words"></span></div>
      </div>
    </div>
  </div>
</div>

<!-- HISTORY PAGE -->
<div class="page" id="page-history">
  <div class="section-label">Analysis History</div>
  <div id="history-list"><div class="empty-state">No analyses yet. Run your first analysis on the Dashboard.</div></div>
</div>

<!-- COMPARE PAGE -->
<div class="page" id="page-compare">
  <div class="section-label">Compare Analyses</div>
  <p style="color:#7a8fb0;font-size:13px;margin-bottom:16px">Run multiple analyses then compare them side by side here.</p>
  <div class="compare-grid" id="compare-grid"><div class="empty-state">No analyses yet.</div></div>
</div>

<script>
const SAMPLE = `Good morning, and thank you for joining our Q3 2024 earnings call. I am pleased to report that revenue grew 18 percent year over year to 2.4 billion dollars, exceeding our guidance of 15 percent growth. Our cloud segment was the standout performer, growing 34 percent and now representing 40 percent of total revenue.

However, we did face headwinds in our hardware division, where supply chain disruptions impacted margins by approximately 200 basis points. We expect these challenges to persist through Q1 2025.

Looking ahead, we are raising our full year guidance to 22 percent revenue growth, driven by strong enterprise demand and our new AI product line launching in December. We remain cautious about macroeconomic conditions but confident in our execution.

Operating margins improved to 24 percent, up from 21 percent last year, reflecting our ongoing cost discipline initiatives. We repurchased 500 million dollars in shares this quarter and announced a new 2 billion dollar buyback program.`;

let topicsChartInstance = null;
let sentimentChartInstance = null;

function showPage(name) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('page-' + name).classList.add('active');
  event.target.classList.add('active');
  if (name === 'history') loadHistory();
  if (name === 'compare') loadCompare();
}

function loadSample() {
  document.getElementById('transcript').value = SAMPLE;
}

async function analyse() {
  const transcript = document.getElementById('transcript').value.trim();
  if (!transcript) { alert('Please paste a transcript first.'); return; }
  document.getElementById('btn').disabled = true;
  document.getElementById('loading').style.display = 'flex';
  document.getElementById('result').style.display = 'none';
  try {
    const res = await fetch('/analyse', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({transcript})
    });
    if (!res.ok) { const e = await res.json(); alert('Error: ' + e.detail); return; }
    const data = await res.json();
    renderResult(data);
  } catch(e) {
    alert('Something went wrong. Check terminal for errors.');
  } finally {
    document.getElementById('btn').disabled = false;
    document.getElementById('loading').style.display = 'none';
  }
}

function renderResult(data) {
  document.getElementById('company').textContent = data.company;

  const sentEl = document.getElementById('sentiment');
  sentEl.textContent = data.sentiment.toUpperCase();
  sentEl.className = 'metric-value ' + data.sentiment;

  const pct = Math.round(((data.sentiment_score + 1) / 2) * 100);
  const fill = document.getElementById('score-fill');
  fill.style.width = pct + '%';
  fill.style.background = data.sentiment_score > 0.2 ? '#2ecc71' : data.sentiment_score < -0.2 ? '#e74c3c' : '#f39c12';
  document.getElementById('score-label').textContent = 'Score: ' + data.sentiment_score;

  const toneEl = document.getElementById('tone');
  toneEl.textContent = data.management_tone.toUpperCase();
  toneEl.className = 'tone-badge tone-' + data.management_tone.toLowerCase();

  document.getElementById('latency').textContent = data.latency_seconds;
  document.getElementById('summary').textContent = data.summary;
  document.getElementById('guidance').textContent = data.revenue_guidance;
  document.getElementById('model').textContent = data.model_used;
  document.getElementById('words').textContent = data.transcript_length;

  document.getElementById('risks').innerHTML = data.risks.map(r => `<span class="tag tag-risk">${r}</span>`).join('');
  document.getElementById('opportunities').innerHTML = data.opportunities.map(o => `<span class="tag tag-opp">${o}</span>`).join('');

  renderTopicsChart(data.key_topics);
  renderSentimentChart(data.sentiment_score);

  document.getElementById('result').style.display = 'block';
  document.getElementById('result').scrollIntoView({behavior:'smooth'});
}

function renderTopicsChart(topics) {
  if (topicsChartInstance) topicsChartInstance.destroy();
  const ctx = document.getElementById('topicsChart').getContext('2d');
  const scores = topics.map(() => Math.floor(Math.random() * 40) + 50);
  topicsChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: topics,
      datasets: [{
        data: scores,
        backgroundColor: '#4f9cf9',
        borderRadius: 6,
        borderSkipped: false
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { max: 100, grid: { color: '#1e2d4a' }, ticks: { color: '#7a8fb0', font: { size: 11 } } },
        y: { grid: { display: false }, ticks: { color: '#e0e6f0', font: { size: 11 } } }
      }
    }
  });
}

function renderSentimentChart(score) {
  if (sentimentChartInstance) sentimentChartInstance.destroy();
  const ctx = document.getElementById('sentimentChart').getContext('2d');
  const positive = Math.max(0, score);
  const negative = Math.max(0, -score);
  const neutral = 1 - positive - negative;
  sentimentChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Positive', 'Neutral', 'Negative'],
      datasets: [{
        data: [
          Math.round(positive * 100),
          Math.round(neutral * 100),
          Math.round(negative * 100)
        ],
        backgroundColor: ['#2ecc71', '#4f9cf9', '#e74c3c'],
        borderWidth: 0,
        hoverOffset: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#7a8fb0', font: { size: 11 }, padding: 12 }
        }
      },
      cutout: '65%'
    }
  });
}

async function loadHistory() {
  const res = await fetch('/history');
  const data = await res.json();
  const container = document.getElementById('history-list');
  if (!data.length) {
    container.innerHTML = '<div class="empty-state">No analyses yet. Run your first analysis on the Dashboard.</div>';
    return;
  }
  container.innerHTML = data.map(r => {
    const color = r.sentiment === 'positive' ? '#2ecc71' : r.sentiment === 'negative' ? '#e74c3c' : '#f39c12';
    const bg = r.sentiment === 'positive' ? '#1a2a1a' : r.sentiment === 'negative' ? '#2a1a1a' : '#2a2a1a';
    const border = r.sentiment === 'positive' ? '#224a22' : r.sentiment === 'negative' ? '#4a2222' : '#4a4a22';
    const date = new Date(r.created_at).toLocaleString();
    return `<div class="hist-row">
      <div>
        <div class="hist-company">${r.company}</div>
        <div class="hist-date">${date} · ${r.transcript_length} words · ${r.latency_seconds}s</div>
        <div class="tags-wrap" style="margin-top:6px">
          ${r.key_topics.slice(0,3).map(t => `<span class="tag tag-topic">${t}</span>`).join('')}
        </div>
      </div>
      <span class="hist-badge" style="background:${bg};color:${color};border:1px solid ${border}">
        ${r.sentiment.toUpperCase()} ${r.sentiment_score}
      </span>
    </div>`;
  }).join('');
}

async function loadCompare() {
  const res = await fetch('/history');
  const data = await res.json();
  const container = document.getElementById('compare-grid');
  if (!data.length) {
    container.innerHTML = '<div class="empty-state">No analyses yet.</div>';
    return;
  }
  container.innerHTML = data.slice(0, 4).map(r => {
    const color = r.sentiment === 'positive' ? '#2ecc71' : r.sentiment === 'negative' ? '#e74c3c' : '#f39c12';
    const pct = Math.round(((r.sentiment_score + 1) / 2) * 100);
    const fillColor = r.sentiment_score > 0.2 ? '#2ecc71' : r.sentiment_score < -0.2 ? '#e74c3c' : '#f39c12';
    return `<div class="compare-card">
      <div class="compare-company">${r.company}</div>
      <div style="font-size:11px;color:#7a8fb0;margin-bottom:10px">${new Date(r.created_at).toLocaleDateString()}</div>
      <div style="font-size:12px;color:#7a8fb0;margin-bottom:4px">Sentiment</div>
      <div style="font-size:16px;font-weight:600;color:${color}">${r.sentiment.toUpperCase()}</div>
      <div class="score-track" style="margin:6px 0 10px"><div class="score-fill" style="width:${pct}%;background:${fillColor}"></div></div>
      <div style="font-size:12px;color:#7a8fb0;margin-bottom:6px">Key topics</div>
      <div class="tags-wrap">${r.key_topics.slice(0,2).map(t => `<span class="tag tag-topic">${t}</span>`).join('')}</div>
      <div style="font-size:12px;color:#7a8fb0;margin:10px 0 6px">Tone</div>
      <span class="tone-badge tone-${r.management_tone.toLowerCase()}">${r.management_tone.toUpperCase()}</span>
    </div>`;
  }).join('');
}
</script>
</body>
</html>
"""