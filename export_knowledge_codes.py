"""
export_knowledge_codes.py

用途：
    將 Supabase 的 knowledge_points 表匯出成 CSV，供老師撰寫題目/講義
    MD 檔時查詢對照 knowledge_code。knowledge_points 本身是唯一真實
    來源，本 script 只做「唯讀匯出」，不寫入任何資料。

    匯出的 CSV 之後由使用者手動貼到 Google Sheet 上，作為老師查閱用
    的對照表（單向：Supabase → CSV → Google Sheet，不會反向同步）。

用法：
    python export_knowledge_codes.py
    python export_knowledge_codes.py --output my_export.csv
    python export_knowledge_codes.py --order-by code

需求：
    pip install psycopg2-binary python-dotenv
    （與 import_lectures.py / import_questions.py 共用同一份 .env）

.env 需要的變數：
    DATABASE_URL=postgresql://...
"""

import argparse
import csv
import os
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from dotenv import load_dotenv
import psycopg2

# 用絕對路徑載入 .env，避免因執行指令時所在目錄不同而讀不到
load_dotenv(Path(__file__).resolve().parent / ".env")

TABLE_NAME = "knowledge_points"


def ensure_sslmode(database_url: str) -> str:
    """若連線字串未指定 sslmode，自動補上 sslmode=require；
    若已自帶 sslmode，尊重原值不覆蓋。"""
    parsed = urlparse(database_url)
    query = parse_qs(parsed.query)
    if "sslmode" in query:
        return database_url
    separator = "&" if parsed.query else "?"
    return f"{database_url}{separator}sslmode=require"


def get_database_url() -> str:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("錯誤：未設定環境變數 DATABASE_URL（請確認 .env 是否存在且已填寫）", file=sys.stderr)
        sys.exit(1)
    return ensure_sslmode(database_url)


def export_knowledge_points(output_path: str, order_by: str) -> None:
    database_url = get_database_url()

    conn = psycopg2.connect(database_url)
    try:
        with conn.cursor() as cur:
            # 動態抓欄位，不寫死欄位清單，避免表結構之後增減欄位時
            # script 需要跟著改
            cur.execute(f"SELECT * FROM {TABLE_NAME} ORDER BY {order_by} ASC")
            rows = cur.fetchall()
            column_names = [desc[0] for desc in cur.description]
    finally:
        conn.close()

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        # utf-8-sig：加 BOM，避免 Google Sheet / Excel 開啟中文 CSV 亂碼
        writer = csv.writer(f)
        writer.writerow(column_names)
        writer.writerows(rows)

    print(f"匯出完成：共 {len(rows)} 筆，寫入 {output_path}")


def main():
    parser = argparse.ArgumentParser(description="匯出 knowledge_points 對照表為 CSV")
    parser.add_argument(
        "--output", default="knowledge_points_export.csv",
        help="輸出檔案路徑（預設：knowledge_points_export.csv）"
    )
    parser.add_argument(
        "--order-by", default="code",
        help="排序依據欄位（預設：code）"
    )
    args = parser.parse_args()

    export_knowledge_points(args.output, args.order_by)


if __name__ == "__main__":
    main()
