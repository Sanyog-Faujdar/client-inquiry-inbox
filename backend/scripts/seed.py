from decimal import Decimal

from sqlalchemy import select

from dependencies.db import SessionLocal
from models import Client, Inquiry, Message, Studio, StudioProjectType
from models.enums import InquiryStatus, MessageSender, ProjectType

# Limited seed client data
SEED_CLIENT_EMAILS = (
    "sanyog@example.com",
    "aman@example.com",
    "sneha@example.com",
)


def seed() -> None:
    if SessionLocal is None:
        raise RuntimeError("DATABASE_URL is not configured")

    db = SessionLocal()
    try:
        # Checking srleady exested seed data
        existing_seed_client = db.scalar(select(Client.client_id).where(Client.email.in_(SEED_CLIENT_EMAILS)))
        if existing_seed_client is not None:
            print("Seed clients already exist; skipping seed data.")
            return

        # Client object 1
        sanyog = Client(
            name="sanyog",
            email="sanyog@example.com",
            phone_number="+12025550101",
        )
        # Client object 2
        aman = Client(
            name="aman",
            email="aman@example.com",
            phone_number="+12025550102",
        )
        # Client object 3
        sneha = Client(
            name="sneha",
            email="sneha@example.com",
            phone_number="+12025550103",
        )

        # Studio object 1
        cedar_form = Studio(
            name="Cedar & Form Studio",
            min_budget=Decimal("100000.00"),
            project_type_links=[
                StudioProjectType(project_type=ProjectType.RESIDENTIAL),
                StudioProjectType(project_type=ProjectType.HOSPITALITY),
            ],
        )
        # Studio object 2
        fieldline = Studio(
            name="Fieldline Architecture",
            min_budget=Decimal("250000.00"),
            project_type_links=[
                StudioProjectType(project_type=ProjectType.COMMERCIAL),
                StudioProjectType(project_type=ProjectType.INSTITUTIONAL),
            ],
        )
        # Studio object 3
        northstar = Studio(
            name="Northstar Spatial Studio",
            min_budget=Decimal("75000.00"),
            project_type_links=[
                StudioProjectType(project_type=ProjectType.HEALTHCARE),
                StudioProjectType(project_type=ProjectType.INDUSTRIAL),
            ],
        )

        # Inquiry object 1
        new_inquiry = Inquiry(
            studio=cedar_form,
            client=sanyog,
            project_type=ProjectType.RESIDENTIAL,
            city="Portland",
            budget=Decimal("180000.00"),
            timeline="Start within 6 months",
            description="Renovate a fictional two-bedroom home with a brighter kitchen and accessible entry.",
            status=InquiryStatus.NEW,
            outside_criteria=False,
            contact_share_token_hash=None,
            contact_shared_at=None,
        )
        # Inquiry object 2
        replied_inquiry = Inquiry(
            studio=cedar_form,
            client=aman,
            project_type=ProjectType.COMMERCIAL,
            city="Salem",
            budget=Decimal("80000.00"),
            timeline="Planning for next year",
            description="Plan a small fictional neighborhood bookshop and reading area.",
            status=InquiryStatus.REPLIED,
            outside_criteria=True,
            contact_share_token_hash=None,
            contact_shared_at=None,
        )
        # Inquiry object 3
        proposal_inquiry = Inquiry(
            studio=fieldline,
            client=sneha,
            project_type=ProjectType.COMMERCIAL,
            city="Eugene",
            budget=Decimal("450000.00"),
            timeline="Begin design this autumn",
            description="Design a fictional community market with flexible shared spaces.",
            status=InquiryStatus.PROPOSAL_SENT,
            outside_criteria=False,
            contact_share_token_hash=None,
            contact_shared_at=None,
        )
        # Inquiry object 4
        declined_inquiry = Inquiry(
            studio=northstar,
            client=sanyog,
            project_type=ProjectType.HEALTHCARE,
            city="Bend",
            budget=Decimal("50000.00"),
            timeline="Seeking an initial plan this year",
            description="Plan a fictional small therapy and wellness clinic.",
            status=InquiryStatus.DECLINED,
            outside_criteria=True,
            contact_share_token_hash=None,
            contact_shared_at=None,
        )

        # Databse Query to add clients , inquiry studio object
        db.add_all(
            [
                sanyog,
                aman,
                sneha,
                cedar_form,
                fieldline,
                northstar,
                new_inquiry,
                replied_inquiry,
                proposal_inquiry,
                declined_inquiry,
            ]
        )
        # Database query to add message object
        db.add_all(
            [
                Message(
                    inquiry=replied_inquiry,
                    sender_type=MessageSender.STUDIO,
                    body="Thanks for sharing the brief. We would be glad to discuss the concept and timing.",
                ),
                Message(
                    inquiry=proposal_inquiry,
                    sender_type=MessageSender.STUDIO,
                    body="We have sent an initial fictional proposal for your review.",
                ),
                Message(
                    inquiry=declined_inquiry,
                    sender_type=MessageSender.STUDIO,
                    body="Thanks for considering our studio. We are unable to take on this project at this time.",
                ),
            ]
        )

        db.commit()
        print("Seeded 3 studios, 3 clients, 4 inquiries, and 3 messages.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
