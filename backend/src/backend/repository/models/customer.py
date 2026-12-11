from datetime import datetime
from sqlmodel import SQLModel, Field

class Customer(SQLModel, table=True):
    customer_id: str = Field(default=None, primary_key=True)
    first_name: str
    last_name: str
    email: str = Field(unique=True, regex=r"[^@]+@[^@]+\.[^@]+") # check contains @
    phone_number: str = Field(regex=r"^\d{4,15}$")
    customer_segment: str
    date_joined: datetime