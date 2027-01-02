from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from dependencies.db import get_db
from models.enums import InquiryStatus
from schemas.inquiries import (
    ClientContactRead,
    ContactShareRequest,
    ContactShared,
    InquiryCreated,
    InquiryListItem,
    InquiryStatusRead,
    InquiryHistoryRead,
    MessageRead,
    InquiryCreate,
    StudioReplyCreate,
    StudioStatusUpdate,
)
from services.inquiries import (
    ClientContactConflict,
    InquiryFinalized,
    InvalidContactShareToken,
    add_studio_reply,
    create_inquiry,
    get_studio_inquiry,
    list_studio_inquiries,
    share_contact_details,
    update_studio_inquiry_status,
)


router = APIRouter(tags=["inquiries"])

# Endpoint for client to register inquiry with details
# Handle by services/inquiries folder function create_inquiry
@router.post("/studios/{studio_id}/inquiries", response_model=InquiryCreated, status_code=status.HTTP_201_CREATED)
def submit_inquiry(studio_id: int, payload: InquiryCreate, db: Session = Depends(get_db)) -> InquiryCreated:
    try:
        result = create_inquiry(db, studio_id, payload)
    except ClientContactConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email and phone must identify the same client.",
        ) from exc
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Studio not found")

    inquiry, raw_share_token = result
    return InquiryCreated(
        inquiry_id=inquiry.inquiry_id,
        status=inquiry.status,
        outside_criteria=inquiry.outside_criteria,
        contact_share_token=raw_share_token,
    )

# Endpoint for inquires on any studio
# Handle by services/inquiries folder function list_studio_inquiries
@router.get("/studios/{studio_id}/inquiries", response_model=list[InquiryListItem])
def list_inquiries(
    studio_id: int,
    status_filter: InquiryStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[InquiryListItem]:

    inquiries = list_studio_inquiries(db, studio_id, status_filter)
    if inquiries is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Studio not found")
    return inquiries

# Endpoint for specific inquiry to specific studio by which client
# Handle by services/inquiries folder function get_studio_inquiry
@router.get("/studios/{studio_id}/inquiries/{inquiry_id}", response_model=InquiryHistoryRead)
def get_inquiry_history(studio_id: int, inquiry_id: int, db: Session = Depends(get_db)) -> InquiryHistoryRead:
    inquiry = get_studio_inquiry(db, studio_id, inquiry_id)
    if inquiry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found")

    contact_details = None
    if inquiry.contact_shared_at is not None:
        contact_details = ClientContactRead.model_validate(inquiry.client)

    return InquiryHistoryRead(
        inquiry_id=inquiry.inquiry_id,
        project_type=inquiry.project_type,
        city=inquiry.city,
        budget=inquiry.budget,
        timeline=inquiry.timeline,
        status=inquiry.status,
        outside_criteria=inquiry.outside_criteria,
        created_at=inquiry.created_at,
        client_name=inquiry.client.name,
        description=inquiry.description,
        contact_details=contact_details,
        messages=[
            MessageRead.model_validate(message)
            for message in sorted(inquiry.messages, key=lambda item: item.created_at)
        ],
    )

# Endpoint storing inquiries reply by studio in messages 
# Handle by services/inquiries folder function reply_to_inquiry
@router.post("/studios/{studio_id}/inquiries/{inquiry_id}/messages", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
def reply_to_inquiry(studio_id: int, inquiry_id: int, payload: StudioReplyCreate, db: Session = Depends(get_db)) -> MessageRead:
    try:
        message = add_studio_reply(db, studio_id, inquiry_id, payload)
    except InquiryFinalized as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot reply after an inquiry is marked proposal sent or declined.",
        ) from exc
    if message is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found")
    return MessageRead.model_validate(message)

# Endpoint to handle updates in status of inquiry
# Handle by services/inquiries folder function update_studio_inquiry_status
@router.patch("/studios/{studio_id}/inquiries/{inquiry_id}/status", response_model=InquiryStatusRead)
def set_inquiry_status(studio_id: int, inquiry_id: int, payload: StudioStatusUpdate, db: Session = Depends(get_db)) -> InquiryStatusRead:
    try:
        inquiry = update_studio_inquiry_status(db, studio_id, inquiry_id, payload)
    except InquiryFinalized as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A finalized inquiry cannot be moved to a different final status.",
        ) from exc
    if inquiry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found")
    return InquiryStatusRead(inquiry_id=inquiry.inquiry_id, status=inquiry.status)

# Endpoint to make client details avilable studio
@router.post("/inquiries/{inquiry_id}/share-contact", response_model=ContactShared)
def share_contact(inquiry_id: int, payload: ContactShareRequest, db: Session = Depends(get_db)) -> ContactShared:
    try:
        inquiry = share_contact_details(db, inquiry_id, payload.token)
    except InvalidContactShareToken as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid contact sharing token.",
        ) from exc
    if inquiry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found")

    shared_at = inquiry.contact_shared_at
    if shared_at is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Share timestamp was not set")
    
    return ContactShared(
        inquiry_id=inquiry.inquiry_id,
        contact_shared_at=shared_at,
        email=inquiry.client.email,
        phone_number=inquiry.client.phone_number,
    )
