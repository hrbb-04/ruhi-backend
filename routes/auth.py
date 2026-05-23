from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from datetime import datetime, timedelta
from pydantic import BaseModel
from database.schemas import User
from passlib.context import CryptContext
from jose import jwt, JWTError
from config import SECRET_KEY, ALGORITHM
import smtplib
from email.mime.text import MIMEText
from config import SMTP_USER, SMTP_PASSWORD, SMTP_SERVER, SMTP_PORT
import secrets

router = APIRouter(tags=["Authentication"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__ident="2b")

# Password hashing
def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Token generation
def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Models
class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# Routes
@router.post("/register")
async def register(user: UserCreate):
    existing_user = await User.find_one(User.email == user.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = hash_password(user.password)
    new_user = User(name=user.name, email=user.email, password=hashed_password)
    await new_user.insert()
    return {"message": "User created successfully"}

@router.post("/login")
async def login(user_data: dict):
    email = user_data.get("email")
    password = user_data.get("password")
    
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password required")
    
    user = await User.find_one(User.email == email)
    if not user or not verify_password(password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(days=7)
    )
    return LoginResponse(access_token=access_token, token_type="bearer")

@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    user = await User.find_one(User.email == request.email)
    if not user:
        # Don't reveal if user exists for security
        return {"message": "If an account exists, a reset email has been sent"}
    
    # Generate reset token (valid for 1 hour)
    reset_token = secrets.token_urlsafe(32)
    user.reset_token = reset_token
    user.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
    await user.save()
    
    # Send email with reset link
    reset_link = f"http://localhost:5173/reset-password/{reset_token}"
    message = MIMEText(
        f"Click the link to reset your password: {reset_link}\n\n"
        "If you didn't request this, please ignore this email."
    )
    message['Subject'] = 'Password Reset Request'
    message['From'] = SMTP_USER
    message['To'] = user.email
    
    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, [user.email], message.as_string())
    except Exception as e:
        print(f"Email sending failed: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="Failed to send reset email"
        )
    
    return {"message": "Reset email sent"}

@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest):
    user = await User.find_one(
        User.reset_token == request.token,
        User.reset_token_expiry > datetime.utcnow()
    )
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    
    user.password = hash_password(request.new_password)
    user.reset_token = None
    user.reset_token_expiry = None
    await user.save()
    return {"message": "Password reset successful"}