"""add tasks table

Revision ID: 0002
Revises: 0001
Create Date: 2025-10-14 00:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'tasks',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('user_id', sa.BigInteger(), nullable=False, index=True),
        sa.Column('text', sa.String(length=2048), nullable=False),
        sa.Column('date', sa.String(length=64), nullable=True),
        sa.Column('done', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('tasks')



