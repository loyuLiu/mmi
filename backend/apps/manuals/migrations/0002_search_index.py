"""為章節標題與正文建立 pg_trgm 三元組 GIN 索引（中文關鍵字子串搜索）。"""
from django.db import migrations

forward_sql = """
CREATE INDEX IF NOT EXISTS manuals_section_title_trgm
    ON manuals_section USING GIN (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS manuals_section_content_trgm
    ON manuals_section USING GIN (content_markdown gin_trgm_ops);
"""

reverse_sql = """
DROP INDEX IF EXISTS manuals_section_content_trgm;
DROP INDEX IF EXISTS manuals_section_title_trgm;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("manuals", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(forward_sql, reverse_sql),
    ]
