from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Numeric, String, Text, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dependencies.db import Base
from models.enums import INQUIRY_STATUS_DB_ENUM, PROJECT_TYPE_DB_ENUM, InquiryStatus, ProjectType

#Checks the presence of imports, avoid circular import
if TYPE_CHECKING:
    from models.clients import Client
    from models.messages import Message
    from models.studios import Studio

# inquiries table and its columns
class Inquiry(Base):
    __tablename__ = "inquiries"
    __table_args__ = (
        CheckConstraint("budget >= 0", name="ck_inquiries_budget_nonnegative"),
    )

    inquiry_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    studio_id: Mapped[int] = mapped_column(ForeignKey("studios.studio_id"), nullable=False, index=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.client_id"), nullable=False, index=True)

    project_type: Mapped[ProjectType] = mapped_column(PROJECT_TYPE_DB_ENUM, nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    timeline: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[InquiryStatus] = mapped_column(INQUIRY_STATUS_DB_ENUM, nullable=False, default=InquiryStatus.NEW)
    outside_criteria: Mapped[bool] = mapped_column(Boolean, nullable=False)

    # The raw sharing token is returned only to the client; only its hash is stored.
    contact_share_token_hash: Mapped[str | None] = mapped_column(String(128))
    contact_shared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    #Query db mai insert hone k time
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    #Relationship establishment for accessing related data whith Studio, Client and Message
    studio: Mapped["Studio"] = relationship(back_populates="inquiries")
    client: Mapped["Client"] = relationship(back_populates="inquiries")
    messages: Mapped[list["Message"]] = relationship(back_populates="inquiry", cascade="all, delete-orphan")
