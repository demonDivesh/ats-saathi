"""Initial ATS Saathi schema.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("default_feedback_mode", sa.String(length=24), nullable=False, server_default="standard"),
        sa.Column("default_language", sa.String(length=16), nullable=False, server_default="en"),
        sa.Column("default_profile_mode", sa.String(length=24), nullable=False, server_default="auto"),
        sa.Column("allow_history_storage", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("theme", sa.String(length=16), nullable=False, server_default="light"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "consent_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("consent_type", sa.String(length=64), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        sa.Column("policy_version", sa.String(length=24), nullable=False, server_default="1.0.0"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_consent_records_user_id", "consent_records", ["user_id"])

    op.create_table(
        "scoring_configurations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("version", sa.String(length=24), nullable=False, unique=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("weights_json", sa.JSON(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "analysis_sessions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_title", sa.String(length=200), nullable=False, server_default="Target Role"),
        sa.Column("company_name", sa.String(length=160), nullable=True),
        sa.Column("profile_mode", sa.String(length=24), nullable=False, server_default="auto"),
        sa.Column("feedback_mode", sa.String(length=24), nullable=False, server_default="standard"),
        sa.Column("feedback_language", sa.String(length=16), nullable=False, server_default="en"),
        sa.Column("algorithm_version", sa.String(length=24), nullable=False, server_default="1.0.0"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_analysis_sessions_user_id", "analysis_sessions", ["user_id"])
    op.create_index("ix_analysis_sessions_user_created", "analysis_sessions", ["user_id", "created_at"])

    op.create_table(
        "analysis_results",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("session_id", sa.String(length=36), sa.ForeignKey("analysis_sessions.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("classification", sa.String(length=48), nullable=False),
        sa.Column("mandatory_coverage_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("result_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="ck_score_bounds"),
    )

    op.create_table(
        "saved_reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("session_id", sa.String(length=36), sa.ForeignKey("analysis_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_format", sa.String(length=16), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_saved_reports_session_id", "saved_reports", ["session_id"])


def downgrade() -> None:
    op.drop_table("saved_reports")
    op.drop_table("analysis_results")
    op.drop_table("analysis_sessions")
    op.drop_table("scoring_configurations")
    op.drop_table("consent_records")
    op.drop_table("user_preferences")
    op.drop_table("users")
