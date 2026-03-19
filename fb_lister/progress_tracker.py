"""Track listing progress — persists to progress.json for resume and daily-limit checks."""

import json
import os
from datetime import datetime, date

from .config import PROGRESS_FILE


class ProgressTracker:
    def __init__(self, progress_file: str = PROGRESS_FILE):
        self.path = progress_file
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)
        return {
            "last_updated": None,
            "total": 0,
            "completed": 0,
            "failed": 0,
            "daily_count": {},
            "items": {},
        }

    def save(self):
        self.data["last_updated"] = datetime.now().isoformat()
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def set_total(self, n: int):
        self.data["total"] = n

    def get_status(self, product_id: str) -> str:
        return self.data["items"].get(product_id, {}).get("status", "pending")

    def mark_success(self, product_id: str, fb_url: str = ""):
        today = date.today().isoformat()
        self.data["items"][product_id] = {
            "status": "success",
            "fb_url": fb_url,
            "timestamp": datetime.now().isoformat(),
        }
        self.data["daily_count"][today] = self.data["daily_count"].get(today, 0) + 1
        self.data["completed"] = sum(
            1 for v in self.data["items"].values() if v.get("status") == "success"
        )
        self.save()

    def mark_failed(self, product_id: str, error: str):
        self.data["items"][product_id] = {
            "status": "failed",
            "error": error,
            "timestamp": datetime.now().isoformat(),
        }
        self.data["failed"] = sum(
            1 for v in self.data["items"].values() if v.get("status") == "failed"
        )
        self.save()

    def today_count(self) -> int:
        return self.data["daily_count"].get(date.today().isoformat(), 0)

    def should_break(self, session_count: int, break_after: int) -> bool:
        return session_count > 0 and session_count % break_after == 0

    def get_failed_ids(self) -> list[str]:
        return [
            pid for pid, info in self.data["items"].items()
            if info.get("status") == "failed"
        ]

    def print_status(self):
        d = self.data
        print(f"Last updated : {d.get('last_updated', 'N/A')}")
        print(f"Total        : {d.get('total', 0)}")
        print(f"Completed    : {d.get('completed', 0)}")
        print(f"Failed       : {d.get('failed', 0)}")
        print(f"Today count  : {self.today_count()}")
        print("---")
        for pid, info in d.get("items", {}).items():
            print(f"  [{pid}] {info.get('status', '?')}  {info.get('error', '')}")
