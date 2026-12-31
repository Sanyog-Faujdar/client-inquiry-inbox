from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from dependencies.db import Base

#To avoid circular import and checks the presence of imports
if TYPE_CHECKING:
    from models.inquiries import Inquiry

# clients table and its columns
class Client(Base):
    __tablename__="clients"

    client_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)

    #Relationship establishment for accessing related data whith Inquiry
    inquiries: Mapped[list["Inquiry"]] = relationship(back_populates="client")
   
