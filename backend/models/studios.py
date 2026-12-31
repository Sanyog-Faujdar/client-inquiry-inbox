from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dependencies.db import Base
from models.enums import PROJECT_TYPE_DB_ENUM, ProjectType

#To avoid circular import and checks the presence of imports
if TYPE_CHECKING:
    from models.inquiries import Inquiry

# studios table and its columns
class Studio(Base):
    __tablename__="studios"
    __table_args__ = (
        CheckConstraint("min_budget >= 0", name="ck_studios_min_budget_nonnegative"),
    )

    studio_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    min_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    #Relationship establishment for accessing related data whith StudioProjectType and Inquiry
    #Maintains project type studio have it can be one or many various field 
    project_type_links: Mapped[list["StudioProjectType"]] = relationship(back_populates="studio", cascade="all, delete-orphan")
    inquiries: Mapped[list["Inquiry"]] = relationship(back_populates="studio")

#studio_project_types table and its columns
#This is to manage type of project one studio deals with for customer.
class StudioProjectType(Base):
    __tablename__ = "studio_project_types"

    studio_id: Mapped[int] = mapped_column(ForeignKey("studios.studio_id", ondelete="CASCADE"), primary_key=True)

    project_type: Mapped[ProjectType] = mapped_column(PROJECT_TYPE_DB_ENUM, primary_key=True)

    #Relationship establishment for accessing related data whith Studio
    studio: Mapped["Studio"] = relationship(back_populates="project_type_links")
