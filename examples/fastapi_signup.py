"""Refuse a hateful username at sign-up, hold an ambiguous one for a moderator.
pip install fastapi uvicorn slurguard
Not on PyPI yet: from a clone, build the data once (python3 tools/build_data.py) and run with
PYTHONPATH=python.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from slurguard import create_guard

# maxLength: your field's real limit; no input can then cost more. Rate-limit sign-ups as usual.
guard = create_guard('standard', locale='fr', reserved=True, protect=['YourBrand'], maxLength=64)
app = FastAPI()


class Signup(BaseModel):
    username: str = Field(max_length=64)


@app.post('/signup', status_code=201)
def signup(body: Signup):
    result = guard.check(body.username)
    if result['verdict'] == 'refuse':
        # never repeat the word back: the categories are enough
        raise HTTPException(422, {'error': 'This username is not available.',
                                  'reason': sorted({m['category'] for m in result['matches']})})
    return {'username': body.username, 'needs_review': result['verdict'] == 'review'}
