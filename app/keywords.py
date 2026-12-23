"""Keyword matching and experience-requirement detection. Plain code, no AI."""
import re

# Skill name -> regex for the ways it gets written. Add your own lines here.
SKILLS = {
    "Python": r"python", "SQL": r"sql|mysql|postgresql", "R": r"(?-i:R(?=\s*[,/)]|\s+(?:or|and|programming)\b))",
    "Java": r"java", "C++": r"c\+\+", "Scala": r"scala", "SAS": r"(?-i:SAS)",
    "Machine Learning": r"machine[\s-]learning|(?-i:ML)", "Deep Learning": r"deep[\s-]learning",
    "NLP": r"nlp|natural language processing", "Computer Vision": r"computer vision",
    "Generative AI": r"gen(?:erative)?[\s-]?ai", "LLM": r"llms?|large language models?",
    "RAG": r"(?-i:RAG)|retrieval[\s-]augmented", "Agentic AI": r"agentic|ai agents?",
    "LangChain": r"langchain", "LangGraph": r"langgraph", "Prompt Engineering": r"prompt engineering",
    "Fine-tuning": r"fine[\s-]?tun(?:e|ed|ing)", "Transformers": r"transformers?",
    "Hugging Face": r"hugging\s?face", "TensorFlow": r"tensorflow", "PyTorch": r"pytorch",
    "Keras": r"keras", "Scikit-learn": r"scikit[\s-]?learn|sklearn", "XGBoost": r"xgboost",
    "LightGBM": r"lightgbm", "Pandas": r"pandas", "NumPy": r"numpy", "OpenCV": r"opencv",
    "YOLO": r"yolo(?:v\d+)?", "Object Detection": r"object detection", "Segmentation": r"image segmentation|segmentation models?",
    "Time Series": r"time[\s-]series|forecasting", "Statistics": r"statistics|statistical",
    "A/B Testing": r"a/b test(?:ing|s)?|experiment design", "Regression": r"regression",
    "Classification": r"classification", "Clustering": r"clustering",
    "Recommendation Systems": r"recommend(?:ation|er) (?:systems?|engines?)",
    "Reinforcement Learning": r"reinforcement learning", "Feature Engineering": r"feature engineering",
    "Spark": r"(?:py)?spark", "Hadoop": r"hadoop", "Hive": r"hive", "Kafka": r"kafka",
    "Airflow": r"airflow", "Databricks": r"databricks", "Snowflake": r"snowflake",
    "ETL": r"etl|data pipelines?", "AWS": r"aws|amazon web services|sagemaker",
    "Azure": r"azure", "GCP": r"gcp|google cloud|vertex ai", "Docker": r"docker",
    "Kubernetes": r"kubernetes|k8s", "MLOps": r"ml[\s-]?ops", "MLflow": r"mlflow",
    "CI/CD": r"ci\s?/\s?cd", "Git": r"git|github|gitlab", "Linux": r"linux",
    "REST APIs": r"rest(?:ful)? apis?|fastapi|flask", "Vector Databases": r"vector (?:databases?|stores?|db)|faiss|pinecone|chroma(?:db)?",
    "Tableau": r"tableau", "Power BI": r"power\s?bi", "Excel": r"(?-i:Excel)(?=\s*[,/)]|\s+and\b)|ms excel|microsoft excel",
    "Streamlit": r"streamlit", "Edge AI": r"edge (?:ai|devices?|deployment)",
    "n8n Automation": r"n8n",
}
_PATTERNS = {name: re.compile(rf"(?<![\w+])(?:{rx})(?![\w+])", re.I) for name, rx in SKILLS.items()}


def find_skills(text: str) -> list[str]:
    return [name for name, pattern in _PATTERNS.items() if pattern.search(text)]


_WORDS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten".split(), 1)}
_NUM = r"\d{1,2}(?:\.\d)?|" + "|".join(_WORDS)
_YEARS = re.compile(
    rf"(?<![\w.])(?P<low>{_NUM})\s*(?P<plus>\+)?\s*(?P<range>(?:-|–|—|to)\s*(?:{_NUM})\s*\+?\s*)?"
    rf"(?:years?|yrs?)(?![a-z])", re.I)
# Text just before a number that shows it describes the employer, not the candidate.
_COMPANY = re.compile(r"(we have|we bring|we've|with over|for over|for more than|has over|in just|our)\W*(\w+\W+){0,2}$", re.I)
# What makes "N years" (without a +) a requirement.
_NEED_AFTER = re.compile(r"^\W*(?:\w+\W+){0,6}?(experience|exp\b)", re.I)
_NEED_BEFORE = re.compile(r"(experience\W+(?:of\W+)?|minimum|at least|min\.)\W*(\w+\W+){0,3}$", re.I)


def required_years(text: str) -> float | None:
    """Highest minimum experience the job asks for, or None if it states none."""
    found = []
    for m in _YEARS.finditer(text):
        before, after = text[max(0, m.start() - 45):m.start()], text[m.end():m.end() + 70]
        if _COMPANY.search(before):
            continue
        if m["plus"] or m["range"] or _NEED_AFTER.search(after) or _NEED_BEFORE.search(before):
            low = m["low"].lower()
            value = _WORDS.get(low) or float(low)
            if value <= 25:
                found.append(float(value))
    return max(found, default=None)
