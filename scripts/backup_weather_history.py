#!/usr/bin/env python3
# scripts/backup_weather_history.py
# 备份天气历史数据 - cities, weather_records 和 prediction_records 表

import sqlite3
import shutil
from datetime import datetime
from pathlib import Path


def backup_weather_history():
    """备份天气历史数据表"""
    # 正确路径: 项目根目录下的 data/weather.db（与 backend/app/config.py 中 DATABASE_URL 一致）
    db_path = Path(__file__).parent.parent / "data" / "weather.db"
    backup_dir = Path(__file__).parent.parent / "backups"
    backup_dir.mkdir(exist_ok=True)

    if not db_path.exists():
        print(f"[ERROR] 数据库文件不存在: {db_path}")
        return False

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = backup_dir / f"weather_history_{timestamp}.sql"

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        # 获取表结构和数据 (cities 表放在最前面，因为其他表有外键依赖)
        tables = ['cities', 'weather_records', 'prediction_records']
        sql_lines = []

        for table in tables:
            # 表结构
            cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{table}'")
            result = cursor.fetchone()
            if result:
                sql_lines.append(f"-- 表结构: {table}")
                sql_lines.append(result[0] + ";")
                sql_lines.append("")

            # 表数据
            cursor.execute(f"SELECT * FROM {table}")
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()

            if rows:
                sql_lines.append(f"-- 数据: {table} ({len(rows)} 条记录)")
                for row in rows:
                    values = []
                    for val in row:
                        if val is None:
                            values.append("NULL")
                        elif isinstance(val, int):
                            values.append(str(val))
                        elif isinstance(val, float):
                            values.append(str(val))
                        elif isinstance(val, str):
                            # 转义单引号
                            values.append(f"'{val.replace("'", "''")}'")
                        elif isinstance(val, bytes):
                            values.append(f"X'{val.hex()}'")
                        else:
                            values.append(f"'{str(val)}'")
                    
                    cols = ", ".join(columns)
                    vals = ", ".join(values)
                    sql_lines.append(f"INSERT INTO {table} ({cols}) VALUES ({vals});")
            else:
                sql_lines.append(f"-- 表 {table} 无数据")

            sql_lines.append("")

        conn.close()

        # 写入 SQL 文件
        with open(backup_file, 'w', encoding='utf-8') as f:
            f.write(f"-- 天气历史数据备份\n")
            f.write(f"-- 备份时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"-- 数据库: {db_path}\n")
            f.write("\n")
            f.write("\n".join(sql_lines))

        print(f"[SUCCESS] 备份完成: {backup_file}")
        
        # 获取文件大小
        size = backup_file.stat().st_size
        if size < 1024:
            print(f"[INFO] 备份文件大小: {size} bytes")
        elif size < 1024 * 1024:
            print(f"[INFO] 备份文件大小: {size / 1024:.1f} KB")
        else:
            print(f"[INFO] 备份文件大小: {size / 1024 / 1024:.1f} MB")

        # 清理过期备份 (保留最近 30 天)
        cleanup_old_backups(backup_dir, days=30)

        return True

    except Exception as e:
        print(f"[ERROR] 备份失败: {e}")
        return False


def cleanup_old_backups(backup_dir: Path, days: int):
    """清理过期备份"""
    import time
    cutoff = time.time() - days * 86400

    count = 0
    for backup in backup_dir.glob("weather_history_*.sql"):
        if backup.stat().st_mtime < cutoff:
            backup.unlink()
            count += 1

    if count > 0:
        print(f"[INFO] 清理了 {count} 个过期备份")


if __name__ == "__main__":
    backup_weather_history()
