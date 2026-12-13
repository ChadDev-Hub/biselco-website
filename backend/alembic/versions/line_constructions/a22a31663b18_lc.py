"""lc

Revision ID: a22a31663b18
Revises: cm_nc_triggers
Create Date: 2026-11-04 10:50:55.753143

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

# revision identifiers, used by Alembic.
revision: str = 'a22a31663b18'
down_revision: Union[str, Sequence[str], None] = 'cm_nc_triggers'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE schema if not exists construction;")

    # CONSTRUCTION TABLE MIGRATION
    op.execute(
        """
        ALTER TABLE technical_dep.construction
        SET schema construction;
        """
    )

    # LINE CONSTRUCTION MIGRATION
    op.execute(
        """
        ALTER TABLE technical_dep.line_construction
        SET schema  construction;
        """
    )
    op.execute(
        """
        ALTER TABLE technical_dep.line_construction_image
        SET schema  construction;
        """
    )

    # DISTRIBUTION TRANSFORMER TABLE MIGRATION
    op.execute(
        """
     ALTER TABLE technical_dep.transformer_installation
     SET schema construction;
    """
    )
    op.execute(
        """
        ALTER TABLE technical_dep.transformer_installation_image
        SET schema construction;
        """
    )

    # MAN POWER STATUS
    op.create_table(
        "attendance_status",
        sa.Column("id", sa.Integer(), nullable=False, primary_key=True),
        sa.Column("status", sa.String(), nullable=False, unique=True),
        if_not_exists=True,
        schema="construction",
    )
    op.execute(
        """
        INSERT INTO construction.attendance_status (status)
        VALUES ('Present'), ('Absent'), ('On Leave'), ('Trainings / Seminars'), ('Other')
        ON CONFLICT (status) DO NOTHING;
        """
    )
    # MAN POWER STATUS REPORT
    op.create_table(
        "man_power_status",
        sa.Column("id", sa.Integer(), nullable=False, primary_key=True),
        sa.Column("uuid", sa.UUID(), nullable=True, unique=True),
        sa.Column("construction_id", sa.Integer(), sa.ForeignKey(
            "construction.construction.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=True),
        sa.Column("assigned_personnel", sa.String(), nullable=True),
        sa.Column("attendance_status_id", sa.Integer(), sa.ForeignKey(
            "construction.attendance_status.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=True),
        sa.Column("reason_of_absence", sa.String(), nullable=True),
        sa.Column("is_synced", sa.Boolean(),
                  server_default=sa.false(), nullable=True),
        sa.Column("datetime_synced", sa.DateTime(
            timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(),
                  nullable=True, server_default=sa.false()),
        sa.Column("datetime_deleted", sa.DateTime(
            timezone=True), nullable=True),
        if_not_exists=True,
        schema="construction",
    )
    # VEHICLE REPORT
    op.create_table(
        "vehicle_report",
        sa.Column("id", sa.Integer(), nullable=False, primary_key=True),
        sa.Column("uuid", sa.UUID(), nullable=True, unique=True),
        sa.Column("construction_id", sa.Integer(), sa.ForeignKey(
            "construction.construction.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=True),

        sa.Column("vehicle_name", sa.String(), nullable=True),
        sa.Column("mileage_start", sa.Float(), nullable=True),
        sa.Column("mileage_end", sa.Float(), nullable=True),
        sa.Column("total_mileage", sa.Float(),  sa.Computed(
            "mileage_end - mileage_start", persisted=True), nullable=True),
        sa.Column("is_synced", sa.Boolean(),
                  server_default=sa.false(), nullable=True),
        sa.Column("datetime_synced", sa.DateTime(
            timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(),
                  nullable=True, server_default=sa.false()),
        sa.Column("datetime_deleted", sa.DateTime(
            timezone=True), nullable=True),
        if_not_exists=True,
        schema="construction",
    )

    # DROP TIMESTAMPED COLUMN FOR CONSTRUCTION
    op.drop_column("construction", "timestamp",
                   schema="construction", if_exists=True)

    # ADDITIONAL COLUMN FOR CONSTRUCTION
    op.add_column(
        "construction",
        sa.Column("datetime_synced", sa.DateTime(
            timezone=True), nullable=True),
        schema="construction"
    )

    op.add_column(
        "construction",
        sa.Column("is_synced", sa.Boolean(), nullable=True,
                  server_default=sa.false()),
        schema="construction"
    )

    op.add_column(
        "construction",
        sa.Column("datetime_deleted", sa.DateTime(
            timezone=True), nullable=True),
        schema="construction"
    )

    op.add_column(
        "construction",
        sa.Column("deleted", sa.Boolean(), nullable=True,
                  server_default=sa.false()),
        schema="construction"
    )

    # ADDITIONAL COLUMN FOR LINE CONSTRUCTION

    op.add_column(
        "line_construction",
        sa.Column("date", sa.Date(), nullable=True),
        schema="construction"
    )
    op.add_column(
        "line_construction",
        sa.Column("pct_acc", sa.Float(), nullable=True),
        schema="construction"
    )
    op.create_check_constraint(
        "construction_pct_acc_check",
        "line_construction",
        "pct_acc >= 0 AND pct_acc <= 100",
        schema="construction"
    )
    # DROP LINE CONSTRUCTION IMAGE CONSTRAINTS AND CREATE NEW CONSTRAINTS
    op.drop_constraint(
        "line_construction_image_line_construction_id_fkey",
        table_name="line_construction_image",
        schema="construction",
        type_="foreignkey"
    )
    op.create_foreign_key(
        constraint_name="line_construction_image_line_construction_id_fkey",
        source_table="line_construction_image",
        source_schema="construction",
        local_cols=["line_construction_id"],
        referent_table="line_construction",
        referent_schema="construction",
        remote_cols=["id"],
        ondelete="CASCADE",
        onupdate="CASCADE",
    )

    # ADDITIONAL COLUMN FOR TRANSFORMER INSTALLATION
    op.add_column(
        "transformer_installation",
        sa.Column("date", sa.Date(), nullable=True),
        schema="construction"
    )
    op.add_column(
        "transformer_installation",
        sa.Column("pct_acc", sa.Float(), nullable=True),
        schema="construction"
    )
    op.create_check_constraint(
        "construction_pct_acc_check",
        "transformer_installation",
        "pct_acc >= 0 AND pct_acc <= 100",
        schema="construction"
    )
    # REMOVE TRANSOFORMER INSTALLATION IMAGE CONSTRAINTS AND ADD NEW
    op.drop_constraint(
        constraint_name="transformer_installation_image_transformer_installation_id_fkey",
        table_name="transformer_installation_image",
        schema="construction",
        type_="foreignkey"
    )
    op.create_foreign_key(
        constraint_name="transformer_installation_image_transformer_installation_id_fkey",
        source_table="transformer_installation_image",
        source_schema="construction",
        local_cols=["transformer_installation_id"],
        referent_table="transformer_installation",
        referent_schema="construction",
        remote_cols=["id"],
        ondelete="CASCADE",
        onupdate="CASCADE"
    )
    # ALTER COLUMN AND CHANGE THE TYPE

    op.alter_column(
        "transformer_installation",
        "use_type",
        existing_type=sa.Enum("Sole", "Distribution", name="use_type"),
        type_=sa.String(),
        nullable=True,
        schema="construction"
    )

    op.alter_column(
        table_name="transformer_installation",
        column_name="type",
        existing_type=sa.Text(),
        type_=sa.Integer(),
        new_column_name="transformer_type_id",
        nullable=True,
        schema="construction",
        postgresql_using="type::integer",
        if_exists=True
    )
    op.create_foreign_key(
        "transformer_installation_transofmer_type_id_fkey",
        source_table="transformer_installation",
        referent_table="transformer_type",
        local_cols=["transformer_type_id"],
        remote_cols=["id"],
        ondelete="CASCADE",
        onupdate="CASCADE",
        source_schema="construction",
        referent_schema="gis",
    )
    op.drop_column(
        "transformer_installation",
        "kva_rating",
        schema="construction",
        if_exists=True
    )
    
    # OTHER TASK
    op.create_table(
        "other_task",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("uuid", sa.UUID(), nullable=True, unique=True),
        sa.Column("construction_id", sa.Integer(), sa.ForeignKey("construction.construction.id",ondelete="CASCADE", onupdate="CASCADE"), nullable=True),
        sa.Column("date", sa.Date(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_synced", sa.Boolean(), nullable=True),
        sa.Column("datetime_synced", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=True),
        sa.Column("datetime_deleted", sa.DateTime(), nullable=True),
        sa.Column("municipality_id", sa.Integer(), sa.ForeignKey("gis.municipality.id"), nullable=True),
        sa.Column("village_id", sa.Integer(), sa.ForeignKey("gis.villages.id"), nullable=True),
        sa.Column("pct_acc", sa.Float(), nullable=True),
        
        sa.Column("geometry", Geometry("POINT", srid=4326), nullable=True),
        schema="construction",
        if_not_exists=True
        ),
    op.create_table(
        "other_task_image",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("other_task_id", sa.Integer(), nullable=True),
        sa.Column("image", sa.Text(), nullable=True),
        sa.Column("image_hash", sa.String(64), nullable=True),
        schema="construction",
        if_not_exists=True
    )

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("other_task_image", schema="construction", if_exists=True)
    op.drop_table("other_task", schema="construction", if_exists=True)
    op.add_column(
        "transformer_installation",
        sa.Column("kva_rating", sa.Numeric(
            precision=10, scale=2), nullable=True),
        schema="construction",
        if_not_exists=True
    )

    op.drop_constraint("transformer_installation_transofmer_type_id_fkey",
                       "transformer_installation", schema="construction", if_exists=True)
    op.alter_column(
        table_name="transformer_installation",
        column_name="transformer_type_id",
        existing_type=sa.Integer(),
        type_=sa.Text(),
        new_column_name="type",
        nullable=True,
        schema="construction",
        postgresql_using="transformer_type_id::text",
        if_exists=True
    )

    op.drop_column("construction", "datetime_synced",
                   schema="construction", if_exists=True)
    op.drop_column("construction", "is_synced",
                   schema="construction", if_exists=True)
    op.drop_column("construction", "datetime_deleted",
                   schema="construction", if_exists=True)
    op.drop_column("construction", "deleted",
                   schema="construction", if_exists=True)

    op.drop_constraint("construction_pct_acc_check",
                       "line_construction", schema="construction", if_exists=True)
    op.drop_constraint("construction_pct_acc_check",
                       "transformer_installation", schema="construction", if_exists=True)

    op.drop_column("transformer_installation", "date",
                   schema="construction", if_exists=True)
    op.drop_column("transformer_installation", "pct_acc",
                   schema="construction", if_exists=True)

    op.drop_column("line_construction", "date",
                   schema="construction", if_exists=True)
    op.drop_column("line_construction", "pct_acc",
                   schema="construction", if_exists=True)

    op.drop_table("vehicle_report", schema="construction", if_exists=True)
    op.drop_table("man_power_status", schema="construction", if_exists=True)
    op.drop_table("attendance_status", schema="construction", if_exists=True)

    # DISTRIBUTION TRANSFORMER TABLE MIGRATION
    op.execute(
        """
        ALTER TABLE construction.transformer_installation
        SET schema technical_dep;
        """
    )
    op.execute(
        """
        ALTER TABLE construction.transformer_installation_image
        SET schema technical_dep;
        """
    )

    # LINE CONSTRUCTION MIGRATION
    op.execute(
        """
        ALTER TABLE construction.line_construction
        SET schema technical_dep;
        """
    )
    op.execute(
        """
        ALTER TABLE construction.line_construction_image
        SET schema technical_dep;
        """
    )

    op.execute(
        """
        ALTER TABLE construction.construction
        SET schema technical_dep;
        """
    )
    op.execute("DROP SCHEMA IF EXISTS construction;")
