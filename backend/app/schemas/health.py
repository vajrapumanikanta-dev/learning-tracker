from typing import Literal

from pydantic import BaseModel


class HealthStatus(BaseModel):
    status: Literal["ok"]


class DatabaseReadiness(BaseModel):
    status: Literal["ready"]
