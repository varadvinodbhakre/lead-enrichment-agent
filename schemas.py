"""Output schema. Every field is required, as strict structured output needs."""
from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Person(Strict):
    name: str
    role: str
    linkedin_url: str | None


class Lead(Strict):
    company_overview: str
    target_audience: str
    contact_emails: list[str]
    leadership: list[Person]
    data_confidence: float
