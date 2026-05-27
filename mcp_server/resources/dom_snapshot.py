from pydantic import BaseModel
from typing import List


class DOMSnapshot(BaseModel):
    headings: List[str]
    forms: List[str]
    tables: List[str]
    dialogs: List[str]