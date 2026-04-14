#!/usr/bin/env python3
"""
清理 prediction_records 表中的重复 weather_json 数据

v0.4.1 hotfix: 每条记录只应存储当天的 JSON，不存储整个 daily 数组

运行方式:
    python scripts/clean_prediction_json.py [--dry-run]

选项:
    --dry-run: 只显示预览，不执行更新
"""

import argparse
import sqlite3
from pathlib import Path

# 数据库路径
DB_PATH = Path(__file__).parent.parent / "data" / "weather.db"


def analyze_database():
    """分析数据库中的重复情况"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 统计总记录数和唯一采集次数
    cursor.execute("""
        SELECT
            COUNT(*) as total_records,
            COUNT(DISTINCT city_id || '-' || prediction_date) as unique_fetches,
            SUM(LENGTH(weather_json)) as total_json_bytes
        FROM prediction_records
    """)
    row = cursor.fetchone()

    total_records = row[0]
    unique_fetches = row[1]
    total_json_bytes = row[2]

    # 统计非空 weather_json 的记录数
    cursor.execute("""
        SELECT COUNT(*) FROM prediction_records
        WHERE weather_json IS NOT NULL AND weather_json != ''
    """)
    non_empty_count = cursor.fetchone()[0]

    conn.close()

    return {
        "total_records": total_records,
        "unique_fetches": unique_fetches,
        "total_json_bytes": total_json_bytes,
        "total_json_mb": round(total_json_bytes / 1024 / 1024, 2),
        "non_empty_count": non_empty_count,
        "avg_duplication": round(total_records / unique_fetches, 2) if unique_fetches > 0 else 0,
    }


def preview_cleanup():
    """预览清理结果"""
    stats = analyze_database()

    print("=" * 60)
    print("prediction_records 表 JSON 存储分析")
    print("=" * 60)
    print(f"总记录数: {stats['total_records']}")
    print(f"唯一采集次数: {stats['unique_fetches']}")
    print(f"平均重复倍数: {stats['avg_duplication']}x")
    print(f"非空 JSON 记录: {stats['non_empty_count']}")
    print(f"JSON 总存储: {stats['total_json_mb']} MB")
    print("-" * 60)

    # 计算预期节省
    avg_json_size = stats['total_json_bytes'] / stats['non_empty_count'] if stats['non_empty_count'] > 0 else 0
    single_day_size = avg_json_size / stats['avg_duplication'] if stats['avg_duplication'] > 0 else avg_json_size
    expected_size = single_day_size * stats['total_records']

    print(f"预计优化后大小: {round(expected_size / 1024 / 1024, 2)} MB")
    print(f"预计节省: {round((stats['total_json_bytes'] - expected_size) / 1024 / 1024, 2)} MB")
    print("=" * 60)


def cleanup_json(dry_run: bool = False):
    """清空 weather_json 字段"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if dry_run:
        print("\n[DRY RUN] 预览清理操作:")
        preview_cleanup()
        print("\n实际执行将:")
        print("  - 清空所有 prediction_records.weather_json 字段")
        print("  - 保留解析后的字段数据 (temp_max, temp_min, text_day 等)")
        conn.close()
        return

    # 执行清理
    print("\n执行清理...")
    cursor.execute("""
        UPDATE prediction_records
        SET weather_json = NULL
        WHERE weather_json IS NOT NULL
    """)
    affected = cursor.rowcount

    conn.commit()

    # 验证结果
    cursor.execute("SELECT SUM(LENGTH(weather_json)) FROM prediction_records")
    new_size = cursor.fetchone()[0] or 0

    conn.close()

    print(f"已清空 {affected} 条记录的 weather_json")
    print(f"新 JSON 总大小: {round(new_size / 1024 / 1024, 2)} MB")

    # 显示清理后状态
    print("\n清理完成！")
    preview_cleanup()


def main():
    parser = argparse.ArgumentParser(description="清理重复的 weather_json 数据")
    parser.add_argument("--dry-run", action="store_true", help="只预览，不执行")
    args = parser.parse_args()

    preview_cleanup()
    cleanup_json(dry_run=args.dry_run)


if __name__ == "__main__":
    main()