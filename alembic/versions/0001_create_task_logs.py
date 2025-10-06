"""create task_logs table

Revision ID: 0001
Revises: 
Create Date: 2025-10-06 00:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'task_logs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.BigInteger(), nullable=False, index=True),
        sa.Column('date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('task_text', sa.String(length=2048), nullable=False),
        sa.Column('task_date', sa.String(length=64), nullable=True),
        sa.Column('status', sa.String(length=32), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('task_logs')


