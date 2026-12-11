from datetime import datetime

from pydantic import BaseModel, Field

class CustomerRequest(BaseModel):
    first_name: str
    last_name: str
    email: str = Field(pattern=r"[^@]+@[^@]+\.[^@]+") # check contains @
    phone_number: str = Field(pattern=r"^\d{4,15}$")
    customer_segment: str

class CustomerResponse(BaseModel):
    customer_id: str
    first_name: str
    last_name: str
    email: str
    phone_number: str
    customer_segment: str
    date_joined: datetime
