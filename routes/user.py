from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from database.schemas import User
# from database.connection import get_database
from pymongo import ASCENDING
from datetime import datetime
from pydantic import BaseModel
from jose import JWTError, jwt
from config import SECRET_KEY, ALGORITHM
from datetime import timedelta, datetime
from routes.auth import create_access_token
from database.schemas import EmotionEnum
from pydantic import BaseModel, Field, ConfigDict

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


class ProfileUpdate(BaseModel):
    name: str
    email: str

async def validate_token(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return email
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await User.find_one(User.email == email)
    if user is None:
        raise credentials_exception
    return user

@router.get("/profile")
async def get_user_profile(token_email: str = Depends(validate_token)):
    user = await User.find_one(User.email == token_email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "name": user.name,
        "email": user.email
    }

@router.put("/profile")
async def update_profile(
    update_data: ProfileUpdate,
    token_email: str = Depends(validate_token)
):
    user = await User.find_one(User.email == token_email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if email is already taken
    if update_data.email != user.email:
        existing_user = await User.find_one(User.email == update_data.email)
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already in use")
    
    # Update user
    user.name = update_data.name
    user.email = update_data.email
    await user.save()

    # Create new token with updated email
    new_access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(days=7)
    )
    
    return {
        "message": "Profile updated successfully",
        "access_token": new_access_token,
        "token_type": "bearer"
    }

@router.delete("/profile")
async def delete_profile(token_email: str = Depends(validate_token)):
    user = await User.find_one(User.email == token_email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Delete user
    await user.delete()
    return {"message": "User deleted successfully"}

