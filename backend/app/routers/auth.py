from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import ChangePasswordRequest, LoginRequest, PermissionsModel, UserOut
from app.security import (
    clear_session_cookie,
    create_access_token,
    get_current_user,
    hash_password,
    set_session_cookie,
    verify_password,
)
from app.services.audit import record_audit


router = APIRouter(prefix="/api/auth", tags=["Auth"])


def serialize_user(u: User) -> UserOut:
    return UserOut(
        id=u.id,
        name=u.name,
        email=u.email,
        role=u.role,
        status=u.status,
        is_root_admin=u.is_root_admin,
        last_login_at=u.last_login_at,
        permissions=PermissionsModel(**u.permissions),
    )


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta adresi veya şifre hatalı.",
        )

    if user.status != "Aktif":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu kullanıcı hesabı pasif durumdadır. Yönetici ile iletişime geçin.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    record_audit(
        db=db,
        user=user,
        action="auth.login",
        entity_type="user",
        entity_id=user.id,
        summary=f"{user.name} ({user.email}) oturum açtı.",
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user)
    set_session_cookie(response, token)
    return serialize_user(user)


@router.post("/logout")
def logout(response: Response):
    clear_session_cookie(response)
    return {"ok": True, "message": "Oturum kapatıldı."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mevcut şifreniz hatalı.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    record_audit(
        db=db,
        user=current_user,
        action="auth.change_password",
        entity_type="user",
        entity_id=current_user.id,
        summary=f"{current_user.name} hesap şifresini güncelledi.",
    )
    db.commit()
    return {"ok": True, "message": "Şifreniz başarıyla güncellendi."}
