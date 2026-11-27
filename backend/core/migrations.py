from sqlalchemy import text

from core.db import engine

# 已存在的命名卷数据库不会因 create_all 自动补列，这里做幂等结构迁移。
def migrate():
    with engine.begin() as conn:
        missing = conn.execute(text(
            "SELECT COUNT(*) FROM information_schema.columns "
            "WHERE table_schema = DATABASE() AND table_name = 'lead_shifts' "
            "AND column_name = 'confirmed_voucher'")).scalar()
        if not missing:
            conn.execute(text(
                "ALTER TABLE lead_shifts ADD COLUMN confirmed_voucher VARCHAR(64) NULL"))
