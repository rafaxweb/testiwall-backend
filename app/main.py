import os
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, Security
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from .auth import create_access_token, get_current_user_id, get_password_hash, verify_password
from .database import Base, get_db, init_db

app = FastAPI(title="TestiWall API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


# --- Pydantic schemas ---

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    company_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TestimonialCreate(BaseModel):
    author_name: str
    content: str
    rating: Optional[int] = None
    source_url: Optional[str] = None


class TestimonialResponse(BaseModel):
    id: int
    author_name: str
    content: str
    rating: Optional[int]
    status: str
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class TestimonialApprove(BaseModel):
    testimonial_id: int


# --- Auth endpoints ---

@app.post("/api/auth/register", response_model=TokenResponse)
def register(user: UserCreate, db: Session = Depends(get_db)):
    from .models import User
    existing = db.query(User).filter(User.email == user.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    db_user = User(
        email=user.email,
        password_hash=get_password_hash(user.password),
        company_name=user.company_name,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    token = create_access_token(str(db_user.id))
    return TokenResponse(access_token=token)


@app.post("/api/auth/login", response_model=TokenResponse)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    from .models import User
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token)


# --- Public testimonial submission ---

@app.post("/api/testimonials", response_model=TestimonialResponse)
def submit_testimonial(
    testimonial: TestimonialCreate,
    db: Session = Depends(get_db),
    user_id: Optional[int] = None,
):
    """Public endpoint — anyone can submit a testimonial."""
    from .models import Testimonial
    db_t = Testimonial(
        user_id=user_id or 0,
        author_name=testimonial.author_name,
        content=testimonial.content,
        rating=testimonial.rating,
        source_url=testimonial.source_url,
        status="pending",
    )
    db.add(db_t)
    db.commit()
    db.refresh(db_t)
    return db_t


@app.get("/api/testimonials/approved", response_model=List[TestimonialResponse])
def list_approved(db: Session = Depends(get_db)):
    """Public endpoint — list approved testimonials."""
    from .models import Testimonial
    return (
        db.query(Testimonial)
        .filter(Testimonial.status == "approved")
        .order_by(Testimonial.approved_at.desc())
        .all()
    )


# --- Protected endpoints (require JWT) ---

@app.get("/api/testimonials", response_model=List[TestimonialResponse])
def list_testimonials(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List all testimonials for the authenticated user."""
    from .models import Testimonial
    query = db.query(Testimonial).filter(Testimonial.user_id == int(user_id))
    if status_filter:
        query = query.filter(Testimonial.status == status_filter)
    return query.order_by(Testimonial.created_at.desc()).all()


@app.patch("/api/testimonials/{testimonial_id}/approve")
def approve_testimonial(
    testimonial_id: int,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Approve a testimonial (owner only)."""
    from .models import Testimonial
    t = (
        db.query(Testimonial)
        .filter(Testimonial.id == testimonial_id, Testimonial.user_id == int(user_id))
        .first()
    )
    if not t:
        raise HTTPException(status_code=404, detail="Testimonial not found")
    t.status = "approved"
    t.approved_at = datetime.now(timezone.utc)
    db.commit()
    return {"ok": True}


@app.patch("/api/testimonials/{testimonial_id}/reject")
def reject_testimonial(
    testimonial_id: int,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Reject a testimonial (owner only)."""
    from .models import Testimonial
    t = (
        db.query(Testimonial)
        .filter(Testimonial.id == testimonial_id, Testimonial.user_id == int(user_id))
        .first()
    )
    if not t:
        raise HTTPException(status_code=404, detail="Testimonial not found")
    t.status = "rejected"
    db.commit()
    return {"ok": True}


@app.delete("/api/testimonials/{testimonial_id}")
def delete_testimonial(
    testimonial_id: int,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Delete a testimonial (owner only)."""
    from .models import Testimonial
    t = (
        db.query(Testimonial)
        .filter(Testimonial.id == testimonial_id, Testimonial.user_id == int(user_id))
        .first()
    )
    if not t:
        raise HTTPException(status_code=404, detail="Testimonial not found")
    db.delete(t)
    db.commit()
    return {"ok": True}


@app.get("/api/widgets/{user_id}/testimonials", response_model=List[TestimonialResponse])
def get_widget_testimonials(user_id: int, db: Session = Depends(get_db)):
    """Public embeddable endpoint for approved testimonials (widget use)."""
    from .models import Testimonial
    return (
        db.query(Testimonial)
        .filter(Testimonial.user_id == user_id, Testimonial.status == "approved")
        .order_by(Testimonial.approved_at.desc())
        .all()
    )


@app.get("/health")
def health():
    return {"status": "ok"}
