from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dependencies.db import Base
from models.enums import MESSAGE_SENDER_DB_ENUM, MessageSender

#To avoid circular import checks the presence of imports 
if TYPE_CHECKING:
    from models.inquiries import Inquiry

# messages table and its columns
class Message(Base):
    __tablename__ = "messages"

    message_id: Mapped[int] = mapped_column(primary_key=True)
    inquiry_id: Mapped[int] = mapped_column(ForeignKey("inquiries.inquiry_id", ondelete="CASCADE"),nullable=False,index=True)
    sender_type: Mapped[MessageSender] = mapped_column(MESSAGE_SENDER_DB_ENUM, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    #Relationship establishment for accessing related data whith Inquiry
    inquiry: Mapped["Inquiry"] = relationship(back_populates="messages")
