from sqlalchemy import CheckConstraint, Column, ForeignKey, String, Table

from core.db import metadata


checkin_vouchers = Table('checkin_vouchers', metadata,
    Column('code', String(64), primary_key=True),
    Column('shift', String(64), ForeignKey('lead_shifts.code'), nullable=False),
    Column('checkpoint', String(160), nullable=False),
    Column('scanned_at', String(160), nullable=False),
    Column('source', String(160), nullable=False),
    Column('state', String(160), nullable=False),
    CheckConstraint("state IN ('待复核','已认到场','仅作凭证')"),
)
