from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories import TaskRepository, UserRepository
from app.schemas.auth import TokenResponse, UserLogin, UserOut, UserRegister


class AuthService:
    def __init__(self, db: Session):
        self.users = UserRepository(db)
        self.tasks = TaskRepository(db)

    def register(self, payload: UserRegister) -> TokenResponse:
        if self.users.get_by_email(payload.email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")
        user = self.users.create(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            role=payload.role,
        )
        self.tasks.add_audit_log(user.email, "user.registered", "user", user.id, {"role": user.role})
        token = create_access_token(subject=user.id, role=user.role)
        return TokenResponse(access_token=token, user=UserOut.model_validate(user))

    def login(self, payload: UserLogin) -> TokenResponse:
        user = self.users.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
        token = create_access_token(subject=user.id, role=user.role)
        return TokenResponse(access_token=token, user=UserOut.model_validate(user))
