from pydantic import BaseModel, Field
from typing import List


class ActionHistory(BaseModel):
    steps: List[str] = Field(default_factory=list)