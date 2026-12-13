from pydantic import BaseModel

from app.schemas.job import JobOut


class CvMatch(BaseModel):
    job: JobOut
    reason: str
    """One sentence on why the job fits the CV."""
    missing: str | None = None
    """Something the ad would like (e.g. a language) that the CV doesn't show."""


class CvMatchResult(BaseModel):
    profile_summary: str
    matches: list[CvMatch]
    related: list[CvMatch] = []
    """Jobs outside the person's field where some of their experience still
    helps; only filled when there are few real matches."""
