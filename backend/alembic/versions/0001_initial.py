"""initial schema

Revision ID: 0001_initial
Revises: None
Create Date: 2026-08-04

"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(), primary_key=True, index=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("plan", sa.String(), server_default="Pro"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "projects",
        sa.Column("id", sa.String(), primary_key=True, index=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("language", sa.String(), server_default="python"),
        sa.Column("framework", sa.String(), server_default="fastapi"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "tasks",
        sa.Column("id", sa.String(), primary_key=True, index=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("status", sa.String(), server_default="pending"),
        sa.Column("current_agent", sa.String(), server_default="Planner"),
        sa.Column("attempts", sa.Integer(), server_default="0"),
        sa.Column("plan_json", sa.Text(), nullable=True),
        sa.Column("review_json", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "task_executions",
        sa.Column("id", sa.String(), primary_key=True, index=True),
        sa.Column("task_id", sa.String(), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("command", sa.String(), nullable=False),
        sa.Column("stdout", sa.Text(), server_default=""),
        sa.Column("stderr", sa.Text(), server_default=""),
        sa.Column("exit_code", sa.Integer(), server_default="0"),
        sa.Column("execution_time_ms", sa.Float(), server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "project_files",
        sa.Column("id", sa.String(), primary_key=True, index=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("path", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), server_default=""),
        sa.Column("language", sa.String(), server_default="plaintext"),
        sa.Column("version", sa.Integer(), server_default="1"),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "agent_logs",
        sa.Column("id", sa.String(), primary_key=True, index=True),
        sa.Column("task_id", sa.String(), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("agent_name", sa.String(), nullable=False),
        sa.Column("level", sa.String(), server_default="info"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade():
    op.drop_table("agent_logs")
    op.drop_table("project_files")
    op.drop_table("task_executions")
    op.drop_table("tasks")
    op.drop_table("projects")
    op.drop_table("users")
