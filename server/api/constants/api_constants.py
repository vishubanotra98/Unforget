import os
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv

load_dotenv()


class FxUrlPayload(BaseModel):
    user_name: str = Field(..., min_length=1)
    status_id: str = Field(..., min_length=1)

    @field_validator("user_name", "status_id")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        cleaned = value.strip().lstrip("@")
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned


def build_fx_url(payload: FxUrlPayload) -> str:
    return (
        f"https://api.fxtwitter.com/{payload.user_name}"
        f"/status/{payload.status_id}?about_account=1"
    )


FETCH_LAYER_TOKEN = os.getenv("FETCH_LAYER_API_KEY")
