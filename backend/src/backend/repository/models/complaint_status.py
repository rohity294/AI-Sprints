from enum import Enum


class ComplaintStatus(str, Enum):
    OPEN = "OPEN" 
    UNDER_REVIEW = "UNDER_REVIEW" 
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED" 
    CLOSED = "CLOSED" 