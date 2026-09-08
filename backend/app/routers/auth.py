from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.auth.jwt_handler import verify_password, create_access_token
from app.models.base import User, Engineer
from app.schemas.base import Token, TokenData

router = APIRouter()

@router.post("/login", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    input_user = form_data.username.strip()
    clean_input = ''.join(e for e in input_user if e.isalnum()).lower()

    # 1. Direct match on username
    user = db.query(User).filter(func.lower(User.username) == input_user.lower()).first()

    # 2. Clean match on username
    if not user and clean_input:
        user = db.query(User).filter(func.lower(User.username) == clean_input).first()

    # 3. Match against Engineer name
    if not user:
        eng = db.query(Engineer).filter(
            (func.lower(Engineer.name) == input_user.lower()) |
            (func.lower(func.replace(Engineer.name, ' ', '')) == clean_input)
        ).first()
        if eng and eng.user:
            user = eng.user

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check password strictly against hashed password in database
    is_valid_password = verify_password(form_data.password, user.password_hash)
    if not is_valid_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": access_token, "token_type": "bearer", "role": user.role, "user_id": user.id}

