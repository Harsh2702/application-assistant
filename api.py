"""Local API that n8n calls to score jobs. Start it with start-scorer.bat."""
import base64

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import letter, llm, research, scoring, sheet

app = FastAPI(title="CV scorer")


class Job(BaseModel):
    job_title: str = ""
    company_name: str = ""
    job_description: str = Field(min_length=50)


@app.get("/health")
def health():
    try:
        scoring.check_ready()
        return {"ready": True, "company_research_ready": research.has_key(),
                "groq_limit_reached": llm.blocked(), "groq_tokens_used": llm.tokens_used}
    except scoring.NotReady as e:
        return {"ready": False, "problem": str(e)}


@app.post("/score")
def score(job: Job) -> scoring.Score:
    try:
        return scoring.score_job(job.job_title, job.company_name, job.job_description)
    except scoring.NotReady as e:
        raise HTTPException(503, str(e))
    except Exception as e:
        raise HTTPException(502, f"Scoring failed: {type(e).__name__}: {str(e)[:300]}")


class LetterJob(BaseModel):
    job_url: str
    job_title: str = ""
    company_name: str = ""
    job_description: str = ""
    match_score: float | None = None
    matched_keywords: str = ""


class LetterRequest(BaseModel):
    jobs: list[LetterJob]


@app.post("/cover-letters")
def cover_letters(request: LetterRequest):
    return letter.make_letters([job.model_dump() for job in request.jobs])


class SheetRequest(BaseModel):
    rows: list[dict]


@app.post("/spreadsheet")
def spreadsheet(request: SheetRequest):
    return {"xlsx_base64": base64.b64encode(sheet.make_xlsx(request.rows)).decode()}
