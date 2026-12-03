from pydantic import BaseModel


class ExtractedContent(BaseModel):
    url: str
    platform: str
    title: str | None = None
    author: str | None = None
    text: str
    
    
