from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from models.enums import InquiryStatus, MessageSender, ProjectType

# To load and serialize the input data
# Parent class
class InputSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

# Validation of client details
# Child class
class ClientDetailsInput(InputSchema):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone_number: str = Field(
        min_length=10,
        max_length=15,
        pattern=r"^\+?[0-9\s().-]+$",
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_digits(cls, value: str) -> str:
        digit_count = sum(character.isdigit() for character in value)
        if not 10 <= digit_count <= 15:
            raise ValueError("Phone number must contain between 10 and 15 digits.")
        return value

# Validating input for creating enquiry
# Using ClientDetailInput schema to validate client data
# Child class of InputSchema
class InquiryCreate(InputSchema):
    client: ClientDetailsInput
    project_type: ProjectType
    city: str = Field(min_length=1, max_length=120)
    budget: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    timeline: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=5000)

# Validating input msseage of studio
# Child class of InputSchema
class StudioReplyCreate(InputSchema):
    body: str = Field(min_length=1, max_length=5000)


class StudioStatusUpdate(InputSchema):
    status: Literal["proposal_sent", "declined"]


class StudioCriteriaUpdate(InputSchema):
    min_budget: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    project_types: list[ProjectType] = Field(min_length=1, max_length=6)

    @field_validator("project_types")
    @classmethod
    def project_types_must_be_unique(
        cls, value: list[ProjectType]
    ) -> list[ProjectType]:
        if len(value) != len(set(value)):
            raise ValueError("Project types must not contain duplicates.")
        return value

# Parent class to serailize output schema data
class OutputSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class StudioCriteriaRead(OutputSchema):
    studio_id: int
    min_budget: Decimal
    project_types: list[ProjectType]

# child class of OutputSchema
# Data for inquiry created
class InquiryCreated(OutputSchema):
    inquiry_id: int
    status: InquiryStatus
    outside_criteria: bool
    contact_share_token: str

# Parent class made of Inquiry data
# child class of OutputSchema
class InquiryListItem(OutputSchema):
    inquiry_id: int
    project_type: ProjectType
    city: str
    budget: Decimal
    timeline: str
    status: InquiryStatus
    outside_criteria: bool
    created_at: datetime

# child class of OutputSchema
# Loads data of msg created by studio
class MessageRead(OutputSchema):
    message_id: int
    sender_type: MessageSender
    body: str
    created_at: datetime

# child class of OutputSchema
# serialize and validate otput client contact details 
class ClientContactRead(OutputSchema):
    email: EmailStr
    phone_number: str

# child class of InquiryListItem
# Loads history data of inquires asked , how asked when and what to whom
# Class ClientContactRead use for contact details output schema
class InquiryHistoryRead(InquiryListItem):
    client_name: str
    description: str
    contact_details: ClientContactRead | None
    messages: list[MessageRead]

# child class of OutputSchema
# Outputs the inquiry updated data
class InquiryStatusRead(OutputSchema):
    inquiry_id: int
    status: InquiryStatus

# child class of OutputSchema
# Token validation for contact share
class ContactShareRequest(InputSchema):
    token: str = Field(min_length=32, max_length=128)

# child class of OutputSchema
# Contact details of client to share
class ContactShared(OutputSchema):
    inquiry_id: int
    contact_shared_at: datetime
    email: EmailStr
    phone_number: str
