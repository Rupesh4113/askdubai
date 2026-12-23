"""
CivicResolve AI - Complaints REST API Endpoints
Manages complaint lifecycle, multi-agent analysis invocations, and case history.
"""
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import Complaint, CaseEvent, User
from backend.routes.auth import get_current_user
from backend.services.complaint_service import create_complaint_record, run_complaint_analysis

router = APIRouter(prefix="/api/v1/complaints", tags=["Complaints"])


class ComplaintCreateSchema(BaseModel):
    category: Optional[str] = "defective_product"
    description: str
    merchant: Optional[str] = None
    amount: Optional[float] = None
    purchase_date: Optional[str] = None
    requested_resolution: Optional[str] = None


class ComplaintEventCreateSchema(BaseModel):
    event_type: str
    description: str


class CaseLookupUpdateSchema(BaseModel):
    case_ref: str
    email: str
    reference: Optional[str] = None
    note: Optional[str] = None


@router.post("/lookup")
def lookup_and_update_case(
    req: CaseLookupUpdateSchema,
    db: Session = Depends(get_db)
):
    """
    Privacy-preserving case lookup & update matching n8n 'Update My Case' workflow:
    requires both case_ref and user email to match before returning or updating case history.
    """
    clean_ref = req.case_ref.strip().upper()
    clean_email = req.email.strip().lower()
    if not clean_ref or not clean_email:
        raise HTTPException(status_code=400, detail="Both case reference and email are required.")

    user = db.query(User).filter(User.email == clean_email).first()
    if not user:
        raise HTTPException(status_code=404, detail="No case matches that reference and email. For privacy, cases are only shown when both match.")

    c = db.query(Complaint).filter(
        Complaint.user_id == user.id,
        (Complaint.id == clean_ref) | (Complaint.submission_reference == clean_ref) | (Complaint.title == clean_ref)
    ).first()

    if not c:
        raise HTTPException(status_code=404, detail="No case matches that reference and email. For privacy, cases are only shown when both match.")

    clean_official_ref = (req.reference or "").replace("<", "").replace(">", "").replace("{", "").replace("}", "").strip()[:100]
    clean_note = (req.note or "").replace("<", "").replace(">", "").replace("{", "").replace("}", "").strip()[:1000]

    if clean_official_ref:
        c.submission_reference = clean_official_ref
        c.status = "submitted_by_user"
        c.follow_up_date = (datetime.now(timezone.utc) + timedelta(days=7)).date().isoformat()
        event_type = "reference_recorded"
        desc = f"User reported official reference {clean_official_ref} (self-reported). {clean_note}".strip()
    else:
        if not c.follow_up_date:
            c.follow_up_date = (datetime.now(timezone.utc) + timedelta(days=7)).date().isoformat()
        event_type = "case_viewed"
        desc = f"User viewed the case. {clean_note}".strip()

    ev = CaseEvent(complaint_id=c.id, event_type=event_type, description=desc)
    db.add(ev)
    db.commit()
    db.refresh(c)

    events = [
        {"event_type": e.event_type, "description": e.description, "created_at": e.created_at.isoformat()}
        for e in sorted(c.case_events, key=lambda x: x.created_at)
    ]

    return {
        "case_ref": c.title or c.id,
        "category": c.category,
        "merchant": c.merchant,
        "amount": c.amount,
        "currency": c.currency,
        "jurisdiction": c.jurisdiction,
        "status": c.status,
        "submission_reference": c.submission_reference,
        "follow_up_date": c.follow_up_date,
        "events": events,
        "disclaimer": "CivicResolve AI never submits complaints for you. Reference numbers are self-reported and not verified with the authority."
    }


@router.post("")
def create_complaint(
    req: ComplaintCreateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    complaint = create_complaint_record(
        db=db,
        user_id=current_user.id,
        category=req.category,
        description=req.description,
        merchant=req.merchant,
        amount=req.amount,
        purchase_date=req.purchase_date,
        requested_resolution=req.requested_resolution
    )
    return {
        "id": complaint.id,
        "status": complaint.status,
        "category": complaint.category,
        "merchant": complaint.merchant,
        "amount": complaint.amount,
        "created_at": complaint.created_at.isoformat()
    }


@router.get("")
def list_complaints(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    complaints = db.query(Complaint).filter(Complaint.user_id == current_user.id).order_by(Complaint.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "category": c.category,
            "merchant": c.merchant,
            "amount": c.amount,
            "status": c.status,
            "submission_reference": c.submission_reference,
            "created_at": c.created_at.isoformat()
        }
        for c in complaints
    ]


@router.get("/{complaint_id}")
def get_complaint(
    complaint_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    events = [
        {"event_type": e.event_type, "description": e.description, "created_at": e.created_at.isoformat()}
        for e in c.case_events
    ]
    docs = [
        {"id": d.id, "filename": d.filename, "document_type": d.document_type, "validation_status": d.validation_status}
        for d in c.documents
    ]
    sources = [
        {"title": s.source_title, "url": s.source_url, "snippet": s.snippet}
        for s in c.evidence_sources
    ]

    return {
        "id": c.id,
        "category": c.category,
        "description": c.description,
        "merchant": c.merchant,
        "amount": c.amount,
        "currency": c.currency,
        "purchase_date": c.purchase_date,
        "requested_resolution": c.requested_resolution,
        "jurisdiction": c.jurisdiction,
        "status": c.status,
        "submission_reference": c.submission_reference,
        "draft_complaint_en": c.draft_complaint_en,
        "documents": docs,
        "evidence_sources": sources,
        "events": events,
        "created_at": c.created_at.isoformat()
    }


@router.post("/{complaint_id}/analyze")
def trigger_analysis(
    complaint_id: str,
    user_overrides: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        result = run_complaint_analysis(db, complaint_id, user_overrides)
        return {
            "complaint_id": complaint_id,
            "status": result["status"],
            "verification": result["verification"],
            "resolution_plan": result["resolution_plan"],
            "action_package": result["action_package"],
            "agent_logs": result["agent_logs"]
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{complaint_id}/events")
def add_case_event(
    complaint_id: str,
    req: ComplaintEventCreateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    event = CaseEvent(
        complaint_id=c.id,
        event_type=req.event_type,
        description=req.description
    )
    db.add(event)
    db.commit()
    return {"status": "event_recorded", "event_type": req.event_type}
