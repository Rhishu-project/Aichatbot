from pydantic import BaseModel, Field
from typing import Literal


# Common API request
class TextRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=10000
    )


# 1. Ticket classification
class TicketClassification(BaseModel):

    category: Literal[
        "Login",
        "Payroll",
        "Attendance",
        "Technical",
        "Leave",
        "Other"
    ]

    priority: Literal[
        "Low",
        "Medium",
        "High",
        "Critical"
    ]

    department: Literal[
        "IT Support",
        "HR",
        "Payroll",
        "Administration",
        "General Support"
    ]

    summary: str

    suggested_resolution: str

    requires_human_review: bool


# 2. Employee information extraction
class EmployeeInformation(BaseModel):

    name: str | None

    employee_id: str | None

    department: str | None

    email: str | None

    designation: str | None


# 3. Sentiment analysis
class SentimentResult(BaseModel):

    sentiment: Literal[
        "Positive",
        "Negative",
        "Neutral"
    ]

    reason: str


# 4. Report summarization
class ReportSummary(BaseModel):

    summary: str

    key_points: list[str]

    achievements: list[str]

    pending_items: list[str]

    recommendations: list[str]


# 5. Individual task
class ExtractedTask(BaseModel):

    title: str

    description: str

    assigned_to: str | None

    due_date: str | None

    priority: Literal[
        "Low",
        "Medium",
        "High",
        "Unspecified"
    ]


# Multiple extracted tasks
class TaskExtraction(BaseModel):

    tasks: list[ExtractedTask]