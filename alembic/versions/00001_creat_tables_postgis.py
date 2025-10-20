from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

revision = '0001_create_tables_postgis'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # enable postgis
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    op.create_table(
        'buildings',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('address', sa.Text, nullable=False),
        sa.Column('geom', Geometry(geometry_type='POINT', srid=4326), nullable=False),
    )
    op.create_table(
        'activities',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('parent_id', sa.Integer, sa.ForeignKey('activities.id', ondelete='SET NULL'), nullable=True),
    )
    op.create_table(
        'organizations',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('building_id', sa.Integer, sa.ForeignKey('buildings.id', ondelete='SET NULL'), nullable=True),
    )
    op.create_table(
        'phone_numbers',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('organization_id', sa.Integer, sa.ForeignKey('organizations.id', ondelete='CASCADE')),
        sa.Column('number', sa.String(length=64), nullable=False),
    )
    op.create_table(
        'org_activity',
        sa.Column('organization_id', sa.Integer, sa.ForeignKey('organizations.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('activity_id', sa.Integer, sa.ForeignKey('activities.id', ondelete='CASCADE'), primary_key=True),
    )


def downgrade():
    op.drop_table('org_activity')
    op.drop_table('phone_numbers')
    op.drop_table('organizations')
    op.drop_table('activities')
    op.drop_table('buildings')
    op.execute("DROP EXTENSION IF EXISTS postgis;")
