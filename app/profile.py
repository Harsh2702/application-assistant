"""Contact details printed on cover letters. Set them in .env so they stay out of git."""
import os

from app import config  # noqa: F401  (loads .env)

NAME = os.getenv("PROFILE_NAME", "Your Name")
HEADLINE = os.getenv("PROFILE_HEADLINE", "")
PHONE = os.getenv("PROFILE_PHONE", "")
EMAIL = os.getenv("PROFILE_EMAIL", "")
CITY = os.getenv("PROFILE_CITY", "")
LINK = os.getenv("PROFILE_LINK", "")
