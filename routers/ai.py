# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, HTTPException
from schemas import WordRequest, WordResponse
from jose import jwt
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
import anthropic
import json
import os

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

security = HTTPBearer()
router = APIRouter(prefix="/ai", tags=["ai"])

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except:
        raise HTTPException(status_code=401, detail="Token invalido")

@router.post("/generate", response_model=WordResponse)
def generate_word_info(request: WordRequest, email: str = Depends(get_current_user)):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    prompt = f"""Eres un asistente para aprender idiomas.
Para la palabra "{request.word}" en {request.language}, responde SOLO con un JSON valido con esta estructura exacta:
{{
    "word": "{request.word}",
    "language": "{request.language}",
    "definition": "definicion clara y corta",
    "example": "frase de ejemplo usando la palabra",
    "synonyms": ["sinonimo1", "sinonimo2", "sinonimo3"],
    "quiz": [
        {{
            "question": "pregunta sobre la palabra",
            "options": ["opcion1", "opcion2", "opcion3", "opcion4"],
            "correct": "opcion correcta"
        }},
        {{
            "question": "segunda pregunta",
            "options": ["opcion1", "opcion2", "opcion3", "opcion4"],
            "correct": "opcion correcta"
        }}
    ]
}}
No añadas nada mas, solo el JSON."""
    print("Llamando a la API de Anthropic...")
    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}]
        )
        print("Respuesta recibida:", message.content[0].text)
        raw = message.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```json")[-1].split("```")[0].strip()
        data = json.loads(raw)
        return data
    except Exception as e:
        print("ERROR API:", str(e))
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/word")
def generate_word(request: dict, email: str = Depends(get_current_user)):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    source_lang = request.get("source_lang")
    used_words = request.get("used_words", [])
    used_str = ", ".join(used_words) if used_words else "ninguna"
    prompt = (
        f"Genera UNA palabra aleatoria en {source_lang} de dificultad media. "
        f"No uses estas palabras que ya se han usado: {used_str}. "
        f"Responde SOLO con un JSON asi: "
        f'{{ "word": "la palabra", "hint": "una pista corta de contexto" }} '
        f"Solo el JSON, nada mas."
    )
    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=100,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = message.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```json")[-1].split("```")[0].strip()
        return json.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate")
def validate_answer(request: dict, email: str = Depends(get_current_user)):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    word = request.get("word")
    source_lang = request.get("source_lang")
    target_lang = request.get("target_lang")
    user_answer = request.get("user_answer")
    prompt = (
        f"La palabra \"{word}\" en {source_lang} se ha de traducir al {target_lang}. "
        f"El usuario ha respondido: \"{user_answer}\". "
        f"Es correcta la respuesta? Acepta sinonimos validos, ignora tildes y mayusculas. "
        f"Responde SOLO con un JSON asi: "
        f'{{ "correct": true, "correct_answer": "la traduccion correcta mas comun", "explanation": "explicacion breve" }} '
        f"Solo el JSON, nada mas."
    )
    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=150,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = message.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```json")[-1].split("```")[0].strip()
        return json.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/quiz")
def generate_quiz(request: dict, email: str = Depends(get_current_user)):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    word = request.get("word")
    language = request.get("language")
    translation = request.get("translation")

    prompt = (
        f"La palabra '{word}' en {language} significa '{translation}'. "
        f"Genera 3 traducciones incorrectas pero posibles para  '{word}' en {language}. "
        f"Respuesta NOMES en JSON así: "
        f'{{ "wrong_options": ["opcio1", "opcio2", "opcio3"] }} '
        f"Sólo el JSON, nada mas."
    )

    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=150,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = message.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```json")[-1].split("```")[0].strip()
        data = json.loads(raw)
        options = data["wrong_options"] + [translation]
        import random
        random.shuffle(options)
        return {"options": options, "correct": translation}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))