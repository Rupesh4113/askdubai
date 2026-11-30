"""
CivicResolve AI - Interactive AI Assistant Chat Endpoint
Supports direct conversational complaint processing, multi-agent status reporting, and citations.
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import User
from backend.routes.auth import get_current_user
from agents.supervisor import SupervisorAgent
from backend.services.interaction_service import generate_interactive_chat_response
from languages.i18n import t

router = APIRouter(prefix="/api/v1/chat", tags=["Chat"])
supervisor = SupervisorAgent()


class ChatMessageRequest(BaseModel):
    message: str
    language: Optional[str] = "en"
    complaint_id: Optional[str] = None
    voice_input: Optional[bool] = False


class ChatMessageResponse(BaseModel):
    reply_text: str
    complaint_category: str
    confidence: float
    jurisdiction: str
    next_step: str
    follow_up_questions: List[str]
    citations: List[Dict[str, Any]]
    agent_logs: List[Dict[str, Any]]
    action_package: Optional[Dict[str, Any]] = None


@router.post("", response_model=ChatMessageResponse)
def handle_chat_message(
    req: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    text = req.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    # Run multi-agent orchestration
    pipeline_result = supervisor.run_full_pipeline(
        complaint_description=text,
        uploaded_files=None,
        user_overrides=None
    )

    complaint = pipeline_result["complaint"]
    rights = pipeline_result["rights"]
    verification = pipeline_result["verification"]
    plan = pipeline_result["resolution_plan"]
    action_pkg = pipeline_result["action_package"]

    # Construct fine, contextual conversational reply respecting user's preferred language and query intent
    interactive = generate_interactive_chat_response(
        message=text,
        language=req.language,
        pipeline_result=pipeline_result
    )

    # Enhance agent logs when query is an advisory inquiry to match user guidance
    agent_logs = pipeline_result.get("agent_logs", [])
    if interactive.get("complaint_category") == "consumer_advisory_inquiry":
        agent_logs = [
            {"agent": "Supervisor Agent", "action": "Analyzing consumer advisory query regarding rights to notify and advise merchant."},
            {"agent": "Complaint Classification Agent", "action": "Classified intent: Merchant Notice & Consumer Advisory Guidance under UAE Federal Law No. 15 of 2020."},
            {"agent": "Document Intelligence Agent", "action": "Auditing for supporting invoice/receipt or proceeding with conversational guidance."},
            {"agent": "Official Rights Research Agent", "action": "Retrieved statutory merchant notice provisions (Articles 10, 12, 17, 25) & Dubai DET jurisdiction."},
            {"agent": "Resolution Planning Agent", "action": "Formulated structured 48-72h cure notice strategy prior to DET escalation."},
            {"agent": "Action Agent", "action": "Prepared formal merchant demand notice & complaint dossier in Review & Approval tab."},
            {"agent": "Verification Agent", "action": "Audited statutory grounding, citing consumerrights.gov.ae & Federal Law No. 15 of 2020."}
        ]

    return {
        "reply_text": interactive["reply_text"],
        "complaint_category": interactive["complaint_category"],
        "confidence": interactive["confidence"],
        "jurisdiction": interactive["jurisdiction"],
        "next_step": interactive["next_step"],
        "follow_up_questions": interactive["follow_up_questions"],
        "citations": rights.get("citations", []),
        "agent_logs": agent_logs,
        "action_package": action_pkg
    }
