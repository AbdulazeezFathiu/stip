"""revision_requests.review_alerted_at: when the reviewer was emailed about the draft

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-26
"""
from alembic import op
import sqlalchemy as sa
import stip.models


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('revision_requests', sa.Column('review_alerted_at', stip.models.TZDateTime(timezone=True), nullable=True), schema='stip')


def downgrade() -> None:
    op.drop_column('revision_requests', 'review_alerted_at', schema='stip')
