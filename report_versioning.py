from __future__ import annotations

import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, List

import pandas as pd


class FileVersioningSystem:
    """
    A simple file versioning system for daily-generated CSV financial reports.

    Features:
    - Save reports by date with automatic version numbering
    - Avoid overwriting existing files
    - Track active version using a manifest file
    - Roll back to an older version
    - Clean up old versions automatically
    """

    def __init__(self, base_dir: str = "reports", manifest_name: str = "manifest.json"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        self.manifest_path = self.base_dir / manifest_name
        self.manifest = self._load_manifest()

    def _load_manifest(self) -> dict:
        """Load manifest file if it exists; otherwise create an empty manifest."""
        if self.manifest_path.exists():
            with open(self.manifest_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"reports": {}}

    def _save_manifest(self) -> None:
        """Persist manifest to disk."""
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(self.manifest, f, indent=4)

    def _get_next_version(self, report_date: str) -> int:
        """Return the next available version number for a given date."""
        daily_reports = self.manifest["reports"].get(report_date, {})
        versions = daily_reports.get("versions", [])
        if not versions:
            return 1
        return max(v["version"] for v in versions) + 1

    def _build_filename(self, report_date: str, version: int) -> str:
        """Construct a versioned CSV file name."""
        return f"financial_report_{report_date}_v{version}.csv"

    def save_report(self, df: pd.DataFrame, report_date: Optional[str] = None) -> Path:
        """
        Save a new CSV report without overwriting existing versions.

        If report_date is not provided, today's date will be used.
        """
        if report_date is None:
            report_date = datetime.today().strftime("%Y-%m-%d")

        version = self._get_next_version(report_date)
        filename = self._build_filename(report_date, version)
        file_path = self.base_dir / filename

        df.to_csv(file_path, index=False)

        if report_date not in self.manifest["reports"]:
            self.manifest["reports"][report_date] = {
                "active_version": version,
                "versions": []
            }

        self.manifest["reports"][report_date]["versions"].append({
            "version": version,
            "file": filename,
            "created_at": datetime.now().isoformat()
        })
        self.manifest["reports"][report_date]["active_version"] = version

        self._save_manifest()
        return file_path

    def list_versions(self, report_date: str) -> List[dict]:
        """List all versions for a specific report date."""
        return self.manifest["reports"].get(report_date, {}).get("versions", [])

    def get_active_report(self, report_date: str) -> Optional[Path]:
        """Return the active report file path for a given date."""
        daily_reports = self.manifest["reports"].get(report_date)
        if not daily_reports:
            return None

        active_version = daily_reports.get("active_version")
        for version_info in daily_reports.get("versions", []):
            if version_info["version"] == active_version:
                return self.base_dir / version_info["file"]

        return None

    def rollback(self, report_date: str, target_version: int) -> None:
        """
        Roll back the active report pointer to a previous version.

        This does not modify CSV content.
        It only updates which version is considered active.
        """
        daily_reports = self.manifest["reports"].get(report_date)
        if not daily_reports:
            raise ValueError(f"No reports found for date {report_date}")

        available_versions = [v["version"] for v in daily_reports.get("versions", [])]
        if target_version not in available_versions:
            raise ValueError(
                f"Version {target_version} does not exist for date {report_date}"
            )

        daily_reports["active_version"] = target_version
        self._save_manifest()

    def cleanup_old_versions(
        self,
        keep_last_n_days: Optional[int] = None,
        keep_last_k_versions_per_day: Optional[int] = None
    ) -> None:
        """
        Cleanup old report versions.

        Options:
        - keep_last_n_days: keep only the most recent N report dates
        - keep_last_k_versions_per_day: keep only the most recent K versions for each date

        If both are provided, both cleanup policies are applied.
        """
        report_dates = sorted(self.manifest["reports"].keys())

        # Cleanup by date retention
        if keep_last_n_days is not None and len(report_dates) > keep_last_n_days:
            dates_to_delete = report_dates[:-keep_last_n_days]
            for report_date in dates_to_delete:
                for version_info in self.manifest["reports"][report_date]["versions"]:
                    file_path = self.base_dir / version_info["file"]
                    if file_path.exists():
                        file_path.unlink()
                del self.manifest["reports"][report_date]

        # Cleanup by versions per day
        if keep_last_k_versions_per_day is not None:
            for report_date, report_info in self.manifest["reports"].items():
                versions = sorted(report_info["versions"], key=lambda x: x["version"])
                if len(versions) > keep_last_k_versions_per_day:
                    versions_to_delete = versions[:-keep_last_k_versions_per_day]
                    versions_to_keep = versions[-keep_last_k_versions_per_day:]

                    for version_info in versions_to_delete:
                        file_path = self.base_dir / version_info["file"]
                        if file_path.exists():
                            file_path.unlink()

                    report_info["versions"] = versions_to_keep

                    # If active version was deleted, switch to latest kept version
                    kept_version_numbers = [v["version"] for v in versions_to_keep]
                    if report_info["active_version"] not in kept_version_numbers:
                        report_info["active_version"] = max(kept_version_numbers)

        self._save_manifest()


def create_sample_financial_report(revenue: float, cost: float, profit_margin: float) -> pd.DataFrame:
    """Create a sample daily financial report."""
    return pd.DataFrame({
        "metric": ["revenue", "cost", "profit_margin"],
        "value": [revenue, cost, profit_margin]
    })


def main():
    versioning = FileVersioningSystem(base_dir="reports")

    # Simulate daily report generation
    df_v1 = create_sample_financial_report(100000, 70000, 0.30)
    df_v2 = create_sample_financial_report(102000, 70500, 0.309)

    report_date = "2026-03-26"

    path1 = versioning.save_report(df_v1, report_date=report_date)
    print(f"Saved: {path1}")

    path2 = versioning.save_report(df_v2, report_date=report_date)
    print(f"Saved: {path2}")

    print("\nAvailable versions:")
    for v in versioning.list_versions(report_date):
        print(v)

    active_report = versioning.get_active_report(report_date)
    print(f"\nCurrent active report: {active_report}")

    # Roll back to version 1
    versioning.rollback(report_date, target_version=1)
    active_report = versioning.get_active_report(report_date)
    print(f"Active report after rollback: {active_report}")

    # Cleanup example
    versioning.cleanup_old_versions(keep_last_n_days=7, keep_last_k_versions_per_day=2)
    print("\nCleanup completed.")


if __name__ == "__main__":
    main()