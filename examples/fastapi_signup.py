"""Refuse a hateful username at sign-up, hold an ambiguous one for a moderator.
pip install fastapi uvicorn slurguard
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from slurguard import create_guard

guard = create_guard('standard', locale='fr', reserved=True, protect=['YourBrand'])
app = FastAPI()


class Signup(BaseModel):
    username: str


@app.post('/signup', status_code=201)
def signup(body: Signup):
    result = guard.check(body.username)
    if result['verdict'] == 'refuse':
        # never repeat the word back: the categories are enough
        raise HTTPException(422, {'error': 'This username is not available.',
                                  'reason': sorted({m['category'] for m in result['matches']})})
    return {'username': body.username, 'needs_review': result['verdict'] == 'review'}
