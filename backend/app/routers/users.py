from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.routers.auth import serialize_user
from app.schemas import UserCreate, UserOut, UserUpdate
from app.security import get_current_user, hash_password, require_permission
from app.services.audit import record_audit


router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("", response_model=List[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [serialize_user(u) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manageUsers")),
):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-posta adresi ile kayıtlı bir kullanıcı zaten mevcut.",
        )

    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role.strip() or "Muhasebe & Finans",
        status="Aktif",
        is_root_admin=False,
    )
    user.permissions = payload.permissions.model_dump()
    db.add(user)
    db.flush()

    record_audit(
        db=db,
        user=current_user,
        action="user.create",
        entity_type="user",
        entity_id=user.id,
        summary=f"Yeni kullanıcı oluşturuldu: {user.name} ({user.email})",
        details={"role": user.role},
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manageUsers")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")

    if user.is_root_admin and payload.status == "Pasif":
        raise HTTPException(status_code=400, detail="Ana yönetici hesabı pasif yapılamaz.")

    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.role is not None and not user.is_root_admin:
        user.role = payload.role.strip()
    if payload.status in ("Aktif", "Pasif") and not user.is_root_admin:
        user.status = payload.status
    if payload.password:
        user.password_hash = hash_password(payload.password)
    if payload.permissions is not None and not user.is_root_admin:
        user.permissions = payload.permissions.model_dump()

    record_audit(
        db=db,
        user=current_user,
        action="user.update",
        entity_type="user",
        entity_id=user.id,
        summary=f"Kullanıcı güncellendi: {user.name} (Durum: {user.status})",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manageUsers")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")
    if user.is_root_admin:
        raise HTTPException(status_code=400, detail="Ana yönetici hesabı silinemez.")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Kendi oturumunuzu silemezsiniz.")

    name = user.name
    email = user.email
    record_audit(
        db=db,
        user=current_user,
        action="user.delete",
        entity_type="user",
        entity_id=user_id,
        summary=f"Kullanıcı silindi: {name} ({email})",
    )
    db.delete(user)
    db.commit()
    return {"ok": True, "message": f"'{name}' kullanıcısı silindi."}
