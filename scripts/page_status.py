# Trang thai Page (rieng tu / cong khai) da tham do - dung chung cho cac script engagement.
# Bang: evidence/E_engagement/page_status.csv  (tao/cap nhat boi probe_private_pages.py)
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "evidence", "E_engagement", "page_status.csv")


def load_status(path=PATH):
    """-> {page_id: row}"""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["page_id"]: r for r in csv.DictReader(f)}


def private_pages(path=PATH):
    """-> set page_id da xac nhan RIENG TU (API tra 'Profile is private')."""
    return {p for p, r in load_status(path).items() if r.get("status") == "private"}
