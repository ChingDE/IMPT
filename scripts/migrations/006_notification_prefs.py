"""006_notification_prefs.py — email notification preferences (FR133).

Adds two per-user switches shown in Profile & Settings:
  notif_session_complete  email when a testing session completes
  notif_security_alerts   email on password change, account lockout and
                          sign-in from a new IP address
Both default to on. The production database (restored into Neon with an empty
alembic_version table) gets these columns from db/database.py on API start.
"""
from alembic import op
import sqlalchemy as sa

revision = '006_notification_prefs'
down_revision = '005_cost_analysis'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('notif_session_complete', sa.Boolean(),
                                     nullable=False, server_default=sa.true()))
    op.add_column('users', sa.Column('notif_security_alerts', sa.Boolean(),
                                     nullable=False, server_default=sa.true()))


def downgrade():
    op.drop_column('users', 'notif_security_alerts')
    op.drop_column('users', 'notif_session_complete')
