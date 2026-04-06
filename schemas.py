from pydantic import BaseModel
from typing import List

class WordRequest(BaseModel):
    word: str
    language: str

class QuizQuestion(BaseModel):
    question: str
    options: List[str]
    correct: str

class WordResponse(BaseModel):
    word: str
    language: str
    definition: str
    example: str
    synonyms: List[str]
    quiz: List[QuizQuestion] 
