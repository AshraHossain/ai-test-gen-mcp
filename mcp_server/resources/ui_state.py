from pydantic import BaseModel, Field
from typing import List


class UIElement(BaseModel):
    role: str
    name: str
    selector: str


class UIState(BaseModel):
    page_url: str
    page_title: str
    visible_text: List[str] = Field(default_factory=list)
    inputs: List[UIElement] = Field(default_factory=list)
    buttons: List[UIElement] = Field(default_factory=list)
    links: List[UIElement] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)