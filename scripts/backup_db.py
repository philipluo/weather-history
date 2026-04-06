#!/usr/bin/env python3
# scripts/backup_db.py
# 数据库备份脚本

import sqlite3
import shutil
from datetime import datetime
from pathlib import Path


def backup_database():
    """备份数据库"""
    db_path = Path(__file__).parent.parent / "data" / "weather.db"
    backup_dir = Path(__file__).parent.parent / "backups"
    backup_dir.mkdir(exist_ok=True)

    if not db_path.exists():
        print("数据库文件不存在")
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"weather_{timestamp}.db"

    # SQLite 在线备份
    source = sqlite3.connect(str(db_path))
    dest = sqlite3.connect(str(backup_path))
    source.backup(dest)

    source.close()
    dest.close()

    print(f"备份完成: {backup_path}")

    # 清理过期备份 (保留最近 30 天)
    cleanup_old_backups(backup_dir, days=30)


def cleanup_old_backups(backup_dir: Path, days: int):
    """清理过期备份"""
    import time
    cutoff = time.time() - days * 86400

    count = 0
    for backup in backup_dir.glob("weather_*.db"):
        if backup.stat().st_mtime < cutoff:
            backup.unlink()
            count += 1

    if count > 0:
        print(f"清理了 {count} 个过期备份")


if __name__ == "__main__":
    backup_database()