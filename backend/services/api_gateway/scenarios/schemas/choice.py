from pydantic import BaseModel


class ChoiceRequest(BaseModel):
    choice_id: str
