"""Database bootstrap and default scoring config seeding."""

from sqlalchemy import select

from app.core.version import SCORING_ALGORITHM_VERSION
from app.database.base import Base
from app.database.session import get_engine, get_session_factory
from app.models.entities import ScoringConfiguration
from app.scoring.config import DEFAULT_WEIGHTS


def init_database() -> None:
    """Create tables if missing and seed default scoring configuration."""
    # Import entities so SQLAlchemy metadata is populated.
    from app.models import entities as _entities  # noqa: F401

    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    factory = get_session_factory()
    with factory() as db:
        existing = db.execute(
            select(ScoringConfiguration).where(ScoringConfiguration.version == SCORING_ALGORITHM_VERSION)
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                ScoringConfiguration(
                    version=SCORING_ALGORITHM_VERSION,
                    name="ATS Saathi Standard Weights v1.0.0",
                    weights_json=dict(DEFAULT_WEIGHTS),
                    rationale=(
                        "Starting application-defined weights balancing skills (30%), keywords (20%), "
                        "experience/eligibility (20%), semantic relevance (15%), formatting (10%), and completeness (5%)."
                    ),
                    is_default=True,
                )
            )
            db.commit()
