import hashlib
import hmac
import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from models import Client, Inquiry, Message, Studio, StudioProjectType
from models.enums import InquiryStatus, MessageSender
from schemas.inquiries import (
    InquiryCreate,
    StudioCriteriaUpdate,
    StudioReplyCreate,
    StudioStatusUpdate,
)

# User defined exception
class ClientContactConflict(Exception):
    """The supplied email and phone do not identify the same client."""

# User defined exception
class InquiryFinalized(Exception):
    """A proposal or decline has already finalized this inquiry."""

# User defined exception
class InvalidContactShareToken(Exception):
    """The client supplied a missing or incorrect contact share token."""

# Function to normalize phone number
def normalize_phone_number(phone_number: str) -> str:
    """Remove common formatting while preserving a leading international +."""
    stripped = phone_number.strip()
    digits = "".join(ch for ch in stripped if ch.isdigit())
    return f"+{digits}" if stripped.startswith("+") else digits


def update_studio_criteria(
    db: Session, studio_id: int, payload: StudioCriteriaUpdate
) -> Studio | None:
    studio = db.get(Studio, studio_id)
    if studio is None:
        return None

    studio.min_budget = payload.min_budget
    desired_types = set(payload.project_types)
    existing_types = {
        link.project_type: link for link in studio.project_type_links
    }

    for project_type, link in existing_types.items():
        if project_type not in desired_types:
            studio.project_type_links.remove(link)
    for project_type in desired_types - existing_types.keys():
        studio.project_type_links.append(
            StudioProjectType(project_type=project_type)
        )

    db.commit()
    db.refresh(studio)
    return studio

# Function to get exiting user if not create one and passed new created user
# If created not commited to avoid partial update 
def get_or_create_client(db: Session, payload: InquiryCreate) -> Client:
    email = str(payload.client.email).strip().lower()
    phone_number = normalize_phone_number(payload.client.phone_number)

    email_match = db.scalar(select(Client).where(Client.email == email))
    phone_match = db.scalar(
        select(Client).where(Client.phone_number == phone_number)
    )

    # Checking for existing user
    if email_match is not None or phone_match is not None:
        if (email_match is not None
            and phone_match is not None
            and email_match.client_id == phone_match.client_id
            ):
            return email_match
        raise ClientContactConflict

    # Creating new user
    client = Client( name=payload.client.name, email=email, phone_number=phone_number)
    db.add(client)
    db.flush()
    return client

# Function to create inquiry object for client and inquiry token
def create_inquiry(db: Session, studio_id: int, payload: InquiryCreate) -> tuple[Inquiry, str] | None:
    studio = db.get(Studio, studio_id)
    if studio is None:
        return None

    try:
        client = get_or_create_client(db, payload)
        accepted_types = {
            project_type_link.project_type
            for project_type_link in studio.project_type_links
        }
        outside_criteria = (
            payload.budget < studio.min_budget
            or payload.project_type not in accepted_types
        )

        # Created random token value and hash it to store
        raw_share_token = secrets.token_urlsafe(32)
        share_token_hash = hashlib.sha256(raw_share_token.encode("utf-8")).hexdigest()

        inquiry = Inquiry(
            studio_id=studio.studio_id,
            client_id=client.client_id,
            project_type=payload.project_type,
            city=payload.city,
            budget=payload.budget,
            timeline=payload.timeline,
            description=payload.description,
            status=InquiryStatus.NEW,
            outside_criteria=outside_criteria,
            contact_share_token_hash=share_token_hash,
        )
        db.add(inquiry)
        db.commit()
        db.refresh(inquiry)
        return inquiry, raw_share_token
    except IntegrityError as exc:
        db.rollback()
        email = str(payload.client.email).strip().lower()
        phone_number = normalize_phone_number(payload.client.phone_number)
        email_exists = db.scalar(select(Client.client_id).where(Client.email == email))
        phone_exists = db.scalar(
            select(Client.client_id).where(Client.phone_number == phone_number)
        )
        if email_exists is not None or phone_exists is not None:
            raise ClientContactConflict from exc
        raise
    except Exception:
        db.rollback()
        raise

# Function to get inquiry asked to any studio 
def list_studio_inquiries(db: Session, studio_id: int, status: InquiryStatus | None) -> list[Inquiry] | None:
    if db.get(Studio, studio_id) is None:
        return None

    statement = select(Inquiry).where(Inquiry.studio_id == studio_id)
    if status is not None:
        statement = statement.where(Inquiry.status == status)
    statement = statement.order_by(Inquiry.created_at.desc(), Inquiry.inquiry_id.desc())
    return list(db.scalars(statement).all())

# Function to get client asked inquiry to studio with message ans client info.
def get_studio_inquiry(db: Session, studio_id: int, inquiry_id: int) -> Inquiry | None:
    statement = (
        select(Inquiry).where(
            Inquiry.studio_id == studio_id,
            Inquiry.inquiry_id == inquiry_id,
        ).options(selectinload(Inquiry.client),
        selectinload(Inquiry.messages))
    )
    return db.scalar(statement)

# Function to save studio reply in message and update inquiry status
def add_studio_reply(db: Session, studio_id: int, inquiry_id: int, payload: StudioReplyCreate) -> Message | None:
    inquiry = db.scalar(select(Inquiry).where(
        Inquiry.studio_id == studio_id,
        Inquiry.inquiry_id == inquiry_id)
    )
    if inquiry is None:
        return None
    if inquiry.status in (InquiryStatus.PROPOSAL_SENT, InquiryStatus.DECLINED):
        raise InquiryFinalized

    message = Message(
        inquiry_id=inquiry.inquiry_id,
        sender_type=MessageSender.STUDIO,
        body=payload.body,
    )
    inquiry.status = InquiryStatus.REPLIED
    db.add(message)
    db.commit()
    db.refresh(message)
    return message

# Function to update the status of inquiry if it's not in already propsal sent or declined status
def update_studio_inquiry_status(db: Session, studio_id: int, inquiry_id: int, payload: StudioStatusUpdate) -> Inquiry | None:
    inquiry = db.scalar(select(Inquiry).where(
        Inquiry.studio_id == studio_id,
        Inquiry.inquiry_id == inquiry_id)
    )
    if inquiry is None:
        return None

    new_status = InquiryStatus(payload.status)
    if inquiry.status in (InquiryStatus.PROPOSAL_SENT, InquiryStatus.DECLINED):
        if inquiry.status != new_status:
            raise InquiryFinalized
        return inquiry

    inquiry.status = new_status
    db.commit()
    db.refresh(inquiry)
    return inquiry

# Function to enable contact details avilable to studio if shared not again 
def share_contact_details(db: Session, inquiry_id: int, raw_token: str) -> Inquiry | None:
    inquiry = db.scalar(select(Inquiry)
        .where(Inquiry.inquiry_id == inquiry_id)
        .options(selectinload(Inquiry.client))
    )
    if inquiry is None:
        return None

    supplied_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    stored_hash = inquiry.contact_share_token_hash
    if stored_hash is None or not hmac.compare_digest(supplied_hash, stored_hash):
        raise InvalidContactShareToken

    if inquiry.contact_shared_at is None:
        inquiry.contact_shared_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(inquiry)
    return inquiry
