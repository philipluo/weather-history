#!/usr/bin/env python
"""
压缩现有数据库中的 JSON 字段

运行方式：
    python scripts/compact_json.py --table weather_records
    python scripts/compact_json.py --table prediction_records
    python scripts/compact_json.py --table both --dry-run
"""
import sys
import argparse
import json
from pathlib import Path

# 添加 backend 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.database import SessionLocal
from app.models.weather import WeatherRecord
from app.models.prediction import PredictionRecord


def compact_daily_json(daily_list: list) -> list:
    """压缩 daily 数组"""
    compacted = []
    for day in daily_list:
        compact_day = {
            "fxDate": day.get("fxDate"),
        }

        # 温度字段
        for temp_field in ["tempMax", "tempMin", "tempAvg"]:
            val = day.get(temp_field)
            if val is not None:
                try:
                    compact_day[temp_field] = float(val) if isinstance(val, str) else val
                except (TypeError, ValueError):
                    pass

        # 可选字段（非 null 且非空）
        # 注意：textNight/iconNight/wind 保留以支持扩展
        optional = [
            "textDay", "textNight", "iconDay", "iconNight",
            "windDirDay", "windScaleDay", "wind",
            "humidity", "precip", "pressure", "uvIndex"
        ]

        for field in optional:
            val = day.get(field)
            # 处理字符串 "null" 和真正的 None
            if val is not None and val != "" and val != "null":
                # 尝试转换为数值类型
                if field in ["humidity", "precip", "pressure"]:
                    try:
                        compact_day[field] = float(val) if isinstance(val, str) else val
                    except (TypeError, ValueError):
                        if val != "null":
                            compact_day[field] = val
                elif field == "uvIndex":
                    try:
                        compact_day[field] = int(val) if isinstance(val, str) else val
                    except (TypeError, ValueError):
                        if val != "null":
                            compact_day[field] = val
                else:
                    compact_day[field] = val

        compacted.append(compact_day)

    return compacted


def process_table(table_name: str, batch_size: int = 100, dry_run: bool = False):
    """处理指定表"""
    db = SessionLocal()

    try:
        if table_name == "weather_records":
            Model = WeatherRecord
        elif table_name == "prediction_records":
            Model = PredictionRecord
        else:
            raise ValueError(f"Unknown table: {table_name}")

        # 获取总数
        total = db.query(Model).count()
        print(f"\n{'='*50}")
        print(f"处理表: {table_name}")
        print(f"总记录数: {total}")
        print(f"模式: {'dry-run (仅预览)' if dry_run else '正式执行'}")
        print(f"{'='*50}\n")

        if total == 0:
            print("无记录需要处理")
            return

        processed = 0
        saved_bytes = 0
        sample_shown = False

        # 分批处理
        for offset in range(0, total, batch_size):
            records = db.query(Model).offset(offset).limit(batch_size).all()

            for record in records:
                if not record.weather_json:
                    continue

                # 计算原始大小
                original_size = len(json.dumps(record.weather_json, ensure_ascii=False))

                # 压缩
                daily = record.weather_json.get("daily", [])
                if daily:
                    compacted = {"daily": compact_daily_json(daily)}

                    # 计算压缩后大小
                    new_size = len(json.dumps(compacted, ensure_ascii=False))
                    saved_bytes += original_size - new_size

                    if not sample_shown:
                        # 显示第一条的压缩效果
                        print("示例对比（第一条记录）：")
                        print(f"  原始大小: {original_size} bytes")
                        print(f"  压缩大小: {new_size} bytes")
                        print(f"  压缩率: {(original_size - new_size) / original_size * 100:.1f}%")
                        print(f"\n  原始 JSON 结构键: {list(record.weather_json.keys())}")
                        print(f"  压缩 JSON 结构键: {list(compacted.keys())}")
                        if daily:
                            print(f"\n  原始 daily[0] 键: {list(daily[0].keys())}")
                            print(f"  压缩 daily[0] 键: {list(compacted['daily'][0].keys())}")
                        sample_shown = True

                    if not dry_run:
                        record.weather_json = compacted

            if not dry_run:
                db.commit()

            processed += len(records)
            print(f"  处理进度: {processed}/{total} 条")

        print(f"\n{'='*50}")
        print(f"处理完成!")
        print(f"节省空间: {saved_bytes / 1024 / 1024:.2f} MB")
        print(f"平均每条节省: {saved_bytes / total:.0f} bytes")
        if dry_run:
            print("\n[!] 这是 dry-run 模式，数据未实际修改")
            print("    要正式执行，请去掉 --dry-run 参数")
        print(f"{'='*50}\n")

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="压缩数据库中的 JSON 字段",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python scripts/compact_json.py --table weather_records
  python scripts/compact_json.py --table prediction_records
  python scripts/compact_json.py --table both
  python scripts/compact_json.py --table both --dry-run  # 预览模式
        """
    )
    parser.add_argument(
        "--table",
        choices=["weather_records", "prediction_records", "both"],
        default="both",
        help="要处理的表"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="每批处理记录数"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅预览，不实际修改数据"
    )

    args = parser.parse_args()

    if args.table == "both":
        process_table("weather_records", args.batch_size, args.dry_run)
        process_table("prediction_records", args.batch_size, args.dry_run)
    else:
        process_table(args.table, args.batch_size, args.dry_run)