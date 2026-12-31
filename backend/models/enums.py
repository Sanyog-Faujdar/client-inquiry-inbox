from enum import Enum

from sqlalchemy import Enum as SQLAlchemyEnum

#Defining constant 
class ProjectType(str, Enum):
    RESIDENTIAL = "Residential"
    COMMERCIAL = "Commercial"
    HOSPITALITY = "Hospitality"
    INSTITUTIONAL = "Institutional"
    HEALTHCARE = "Healthcare"
    INDUSTRIAL = "Industrial"

#Defining constant 
class InquiryStatus(str, Enum):
    NEW = "new"
    REPLIED = "replied"
    PROPOSAL_SENT = "proposal_sent"
    DECLINED = "declined"

#Defining constant 
class MessageSender(str, Enum):
    CLIENT = "client"
    STUDIO = "studio"


def enum_values(enum_class: type[Enum]) -> list[str]:
    return [item.value for item in enum_class]


PROJECT_TYPE_DB_ENUM = SQLAlchemyEnum(
    ProjectType,
    name="project_type",
    values_callable=enum_values,
)
INQUIRY_STATUS_DB_ENUM = SQLAlchemyEnum(
    InquiryStatus,
    name="inquiry_status",
    values_callable=enum_values,
)
MESSAGE_SENDER_DB_ENUM = SQLAlchemyEnum(
    MessageSender,
    name="message_sender",
    values_callable=enum_values,
)
