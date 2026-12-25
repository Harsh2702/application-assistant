# Application Assistant (AI Job Search Automation Pipeline)

**From a LinkedIn search to a ranked shortlist and tailored cover letters in your inbox, in one workflow.**

`n8n` · `Python` · `FastAPI` · `Groq` · `Tavily` · `Apify` · `LangGraph` · `Docker`

Job hunting means reading dozens of descriptions to find the few worth applying to. Application Assistant does the first pass: it collects new listings, scores each against your CV, researches the companies that match well and drafts a cover letter for each one.

## The workflow

![The job track workflow in n8n](docs/n8n-workflow.png)

## How it works

```mermaid
flowchart TD
    A[Run workflow in n8n] --> B[Apify: Easy Apply LinkedIn jobs from the past 24 hours]
    B --> C[Drop jobs already seen]
    C --> D[Score each job against the CV]
    D --> E{Score above 6?}
    E -- yes --> F[Tavily company research]
    F --> G[Write and fact check a cover letter]
    G --> H[Save as PDF]
    E -- no --> I[Excel shortlist, best match first]
    H --> I
    I --> J[Email spreadsheet and zip of letters]
    J --> K[Mark jobs as seen]
```

n8n runs in Docker and handles orchestration. A small FastAPI service on the host does the scoring, research and letters.

## What you get

- **An Excel shortlist** ranked by match score, with matched and missing skills, years of experience required, a company summary and source links.
- **A PDF cover letter** for every job scoring above 6, saved in a dated folder and zipped into the email.

## Engineering decisions

| Problem | Decision |
|---|---|
| LLM scores are hard to explain and vary | Hybrid score: 70% deterministic skill matching, 30% LLM judgement |
| Senior roles slip into the shortlist | Required years are parsed from the text; 5 or more costs 3 points |
| LLMs invent achievements | A second fact-check pass, plus code rules that reject unknown numbers, banned phrases and overlong drafts |
| Free-tier token limits | No LLM call when a job cannot reach a letter; long descriptions are trimmed to the requirements; research uses Tavily's own summaries |
| Rate limit hit mid-run | Short limits are waited out. On a long one, scores fall back to keywords, letters are skipped and the email still goes out |
| A failed run could lose jobs | Jobs are marked as seen only after the email is sent |

## Scoring

```text
score = 0.7 × keyword score + 0.3 × LLM score − seniority penalty
```

- **Keyword score:** share of the skills named in the job that also appear in the CV, out of 10. The list is in [`app/keywords.py`](app/keywords.py).
- Jobs with fewer than 3 recognised skills use the LLM score alone.
- Jobs that could not score above 6 even with a perfect LLM rating are scored on keywords only.

## Setup

**You need:** Python 3.10+, Docker Desktop, n8n, and accounts for [Groq](https://console.groq.com), [Tavily](https://tavily.com), [Apify](https://apify.com) and an SMTP mail provider.

### 1. The Python service

```bash
git clone https://github.com/Harsh2702/application-assistant.git
cd application-assistant
python -m venv venv
venv\Scripts\activate          # macOS or Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS or Linux: cp .env.example .env
```

Fill in `.env`, add your CV as `cv.pdf`, then start the service (on Windows, `start-scorer.bat` does the same):

```bash
python -m uvicorn api:app --host 127.0.0.1 --port 8765
```

Check `http://localhost:8765/health` shows `"ready": true`.

### 2. The n8n workflow

1. Install the community node `@apify/n8n-nodes-apify`.
2. Import [`workflow/job-track.json`](workflow/job-track.json).
3. Create a data table named `Previously_Received_Jobs` with text columns `job_title` and `company_name`.
4. Add your Apify and SMTP credentials, and set the email addresses in **Send an Email**.
5. Execute the workflow.

The workflow reaches the service at `host.docker.internal:8765`, which works with Docker Desktop. Change the search titles and location in the Apify node.

### Single-job mode

The original LangGraph agent researches one job URL and writes a full match report:

```bash
streamlit run streamlit_app.py
```

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Readiness, limit status and tokens used |
| `POST /score` | Score one job description |
| `POST /cover-letters` | Research, write and zip letters for a batch of jobs |
| `POST /spreadsheet` | Excel file with clickable job links |

The service has no authentication, so keep it bound to `127.0.0.1`.

## Project structure

```text
api.py                 FastAPI service used by n8n
app/
  scoring.py           hybrid scoring and fallback
  keywords.py          skill list and experience parsing
  llm.py               Groq calls and rate-limit handling
  research.py          Tavily company research, cached
  letter.py            writing rules, fact check, PDF and zip
  profile.py           contact details, read from .env
  graph.py             single-job LangGraph agent
workflow/              n8n workflow export
tests/                 offline unit tests
```

Run the tests, which need no API keys:

```bash
python -m unittest
```

## Limitations

- The workflow is started by hand. A schedule trigger would make it daily.
- Skill matching only knows the skills in its list, and does not weigh required against preferred.
- Duplicates are detected by job title and company, so two openings with the same title can be merged.
- Generated letters can still contain mistakes. Read each one before sending it.
- Text from your CV is sent to Groq.
