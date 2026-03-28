import json
import logging
import os
from typing import List, Optional

from app.models.contract import ContractReport

logger = logging.getLogger(__name__)


class ReportStore:
    def __init__(self, reports_dir: str) -> None:
        self._dir = reports_dir
        os.makedirs(self._dir, exist_ok=True)

    def _path(self, report_id: str) -> str:
        return os.path.join(self._dir, f"{report_id}.json")

    def save(self, report: ContractReport) -> str:
        path = self._path(report.report_id)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(report.model_dump_json(indent=2))
        logger.info("Report saved: %s", path)
        return report.report_id

    def get(self, report_id: str) -> Optional[ContractReport]:
        path = self._path(report_id)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return ContractReport.model_validate(data)
        except Exception as exc:
            logger.error("Failed to load report %s: %s", report_id, exc)
            return None

    def list_all(self) -> List[str]:
        try:
            return [
                fname[:-5]  # strip .json
                for fname in os.listdir(self._dir)
                if fname.endswith(".json")
            ]
        except FileNotFoundError:
            return []
