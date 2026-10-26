"""revision_requests.review_check: the review check's verdict and edited draft (cleared by retention)

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-26
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('revision_requests', sa.Column('review_check', sa.JSON(), nullable=True), schema='stip')


def downgrade() -> None:
    op.drop_column('revision_requests', 'review_check', schema='stip')
