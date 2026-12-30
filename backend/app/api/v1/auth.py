"""Optional JWT authentication, preferences, and consented analysis history endpoints."""

import re
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.database.session import get_db
from app.models.entities import (
    AnalysisResult,
    AnalysisSession,
    ConsentRecord,
    User,
    UserPreference,
)
from app.schemas.api import (
    AuthLoginRequest,
    AuthRegisterRequest,
    HistoryItemSummary,
    PreferencesUpdateRequest,
    SaveHistoryRequest,
)
from app.security.auth import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/v1", tags=["Account & History"], dependencies=[Depends(enforce_rate_limit)])

EMAIL_SIMPLE_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _serialize_user(user: User) -> dict[str, Any]:
    pref = user.preferences
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "preferences": {
            "default_feedback_mode": pref.default_feedback_mode if pref else "standard",
            "default_language": pref.default_language if pref else "en",
            "default_profile_mode": pref.default_profile_mode if pref else "auto",
            "allow_history_storage": pref.allow_history_storage if pref else False,
            "theme": pref.theme if pref else "light",
        },
        "created_at": user.created_at.isoformat(),
    }


@router.post("/auth/register", status_code=201, summary="Create an optional user account")
def register(payload: AuthRegisterRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    email = payload.email.strip().lower()
    if not EMAIL_SIMPLE_RE.match(email):
        raise AppError("Please provide a valid email address.", code="INVALID_EMAIL", status_code=422)
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        raise AppError("An account with this email already exists.", code="EMAIL_EXISTS", status_code=409)

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    user.preferences = UserPreference(allow_history_storage=False)
    db.add(user)
    db.commit()
    db.refresh(user)
    token, expires_in = create_access_token(user.id)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": _serialize_user(user),
    }


@router.post("/auth/login", summary="Sign in with email and password")
def login(payload: AuthLoginRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    email = payload.email.strip().lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError("Invalid email or password.", code="INVALID_CREDENTIALS", status_code=401)
    token, expires_in = create_access_token(user.id)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": _serialize_user(user),
    }


@router.get("/auth/me", summary="Get current authenticated user and preferences")
def me(user: User = Depends(get_current_user)) -> dict[str, Any]:
    return _serialize_user(user)


@router.put("/auth/preferences", summary="Update user preferences and history consent")
def update_preferences(
    payload: PreferencesUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    pref = user.preferences
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    if payload.default_feedback_mode is not None:
        pref.default_feedback_mode = payload.default_feedback_mode
    if payload.default_language is not None:
        pref.default_language = payload.default_language
    if payload.default_profile_mode is not None:
        pref.default_profile_mode = payload.default_profile_mode
    if payload.theme is not None:
        pref.theme = payload.theme
    if payload.allow_history_storage is not None:
        pref.allow_history_storage = payload.allow_history_storage
        db.add(
            ConsentRecord(
                user_id=user.id,
                consent_type="history_storage",
                granted=payload.allow_history_storage,
            )
        )
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.delete("/auth/account", status_code=204, summary="Permanently delete user account and saved data")
def delete_account(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    db.delete(user)
    db.commit()
    return Response(status_code=204)


@router.get("/history", response_model=list[HistoryItemSummary], summary="List consented analysis history")
def list_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[HistoryItemSummary]:
    rows = db.execute(
        select(AnalysisSession, AnalysisResult)
        .join(AnalysisResult, AnalysisResult.session_id == AnalysisSession.id)
        .where(AnalysisSession.user_id == user.id)
        .order_by(AnalysisSession.created_at.desc())
        .limit(50)
    ).all()
    return [
        HistoryItemSummary(
            id=sess.id,
            job_title=sess.job_title,
            company_name=sess.company_name,
            overall_score=res.overall_score,
            classification=res.classification,
            mandatory_coverage_pct=res.mandatory_coverage_pct,
            profile_mode=sess.profile_mode,
            feedback_mode=sess.feedback_mode,
            feedback_language=sess.feedback_language,
            algorithm_version=sess.algorithm_version,
            created_at=sess.created_at,
        )
        for sess, res in rows
    ]


@router.post("/history", status_code=201, summary="Save an analysis result with explicit consent")
def save_history(
    payload: SaveHistoryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not payload.consent_granted:
        raise AppError(
            "Explicit consent is required before saving an analysis to your history.",
            code="CONSENT_REQUIRED",
            status_code=400,
        )
    analysis = payload.analysis
    score = float(analysis.get("overall_score", 0.0))
    if not (0.0 <= score <= 100.0):
        raise AppError("Invalid overall score bounds.", code="VALIDATION_ERROR", status_code=422)

    settings = get_settings()
    feedback = analysis.get("feedback") or {}
    # Record consent event and save result WITHOUT raw resume text.
    db.add(ConsentRecord(user_id=user.id, consent_type="save_analysis_snapshot", granted=True))
    sess = AnalysisSession(
        user_id=user.id,
        job_title=str(analysis.get("job_title") or "Target Role")[:200],
        company_name=(str(analysis["company_name"])[:160] if analysis.get("company_name") else None),
        profile_mode=str(analysis.get("profile_used") or "auto")[:24],
        feedback_mode=str(feedback.get("mode") or "standard")[:24],
        feedback_language=str(feedback.get("language") or "en")[:16],
        algorithm_version=str(analysis.get("algorithm_version") or "1.0.0")[:24],
        expires_at=datetime.now(UTC) + timedelta(days=settings.history_retention_days),
    )
    sess.result = AnalysisResult(
        overall_score=score,
        classification=str(analysis.get("classification") or "Unknown")[:48],
        mandatory_coverage_pct=float(analysis.get("mandatory_coverage_pct") or 0.0),
        result_payload=analysis,
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return {"id": sess.id, "saved_at": sess.created_at.isoformat()}


@router.get("/history/{session_id}", summary="Retrieve a saved analysis snapshot")
def get_history_item(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sess = db.get(AnalysisSession, session_id)
    if sess is None or sess.user_id != user.id or sess.result is None:
        raise AppError("Saved analysis not found.", code="NOT_FOUND", status_code=404)
    return {
        "id": sess.id,
        "created_at": sess.created_at.isoformat(),
        "analysis": sess.result.result_payload,
    }


@router.delete("/history/{session_id}", status_code=204, summary="Delete a saved analysis snapshot")
def delete_history_item(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    sess = db.get(AnalysisSession, session_id)
    if sess is None or sess.user_id != user.id:
        raise AppError("Saved analysis not found.", code="NOT_FOUND", status_code=404)
    db.delete(sess)
    db.commit()
    return Response(status_code=204)
