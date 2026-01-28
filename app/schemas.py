from pydantic import BaseModel ,Field

class QuestionRequest(BaseModel):
    question: str