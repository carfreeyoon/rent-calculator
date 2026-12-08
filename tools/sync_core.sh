#!/bin/sh
# 공용 파이썬 모듈을 Vercel 영업자 화면(front/api/_core)으로 복사한다. 원본을 고치면 이 스크립트를 다시 돌린다.
set -e
cd "$(dirname "$0")/.."
cp quote_core.py customer_v2.py share_store.py sales_guide.py pdf_sheet.py front/api/_core/
rm -rf front/api/_core/customer_ui && cp -r customer_ui front/api/_core/customer_ui
