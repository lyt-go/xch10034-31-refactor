"""模块服务基类：共享查询、登记、动作和统计骨架，业务差异留在各模块文件。"""
from __future__ import annotations

from typing import Any

from app.services.dispatch import dispatch_handling
from app.store import store


class BaseModuleService:
    MODULE = ""
    ENTITY = ""
    LIST_FIELDS: list[str] = []
    REQUIRED_FIELDS: list[str] = []
    STATUS_ORDER: list[str] = []
    ACTION_RULES: dict[str, str] = {}
    NEGATIVE_ACTIONS: list[str] = []
    ACTION_HOLD = None
    # 轮次结案动作：该动作办结入账后，向等待中的继续办理席签发本轮结案凭据。
    ROUND_ACTION: str | None = None

    def list_entries(
        self,
        *,
        filters: dict[str, str] | None = None,
        keyword: str | None = None,
        status: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        rows = list(store.rows(self.MODULE))
        for field, expected in (filters or {}).items():
            if field in self.LIST_FIELDS:
                rows = [
                    row for row in rows
                    if expected.casefold() in str(row.get(field, "")).casefold()
                ]
        if keyword and self.LIST_FIELDS:
            field = self.LIST_FIELDS[0]
            rows = [row for row in rows if keyword.casefold() in str(row.get(field, "")).casefold()]
        if status:
            rows = [row for row in rows if row.get("status") == status]
        total = len(rows)
        start = (page - 1) * size
        return rows[start:start + size], total

    def get_entry(self, entry_id: int) -> dict[str, Any] | None:
        return store.find(self.MODULE, entry_id)

    def create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        with store.edit(self.MODULE):
            return self._create_entry(values)

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing
        rows = store.rows(self.MODULE)
        entry = {"id": max((int(row.get("id", 0)) for row in rows), default=0) + 1}
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = False
        rows.append(entry)
        return entry, []

    def run_action(
        self,
        entry_id: int,
        action: str,
        *,
        via_credential: str | None = None,
    ) -> tuple[dict[str, Any] | None, str]:
        entry, message, _ = self.run_action_with_receipt(
            entry_id, action, via_credential=via_credential)
        return entry, message

    def run_action_with_receipt(
        self,
        entry_id: int,
        action: str,
        *,
        via_credential: str | None = None,
    ) -> tuple[dict[str, Any] | None, str, dict[str, Any] | None]:
        """执行动作并把办结结果入账；回包迟到时可凭回执重新取到这次办理。"""
        with store.edit(self.MODULE):
            entry, message = self._run_action(entry_id, action)
        receipt = None
        if entry is not None:
            receipt = store.record_receipt(
                module=self.MODULE,
                entry_id=entry_id,
                action=action,
                message=message,
                status_after=str(entry.get("status", "")),
                entry_snapshot=entry,
                credential=via_credential,
            )
            self._after_receipt(action, receipt)
        return entry, message, receipt

    def _run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        return dispatch_handling(self, entry_id, action)

    def _after_receipt(self, action: str, receipt: dict[str, Any]) -> None:
        """办结入账后的钩子：轮次结案动作向开放的继续办理席签发结案凭据。"""
        if self.ROUND_ACTION and action == self.ROUND_ACTION:
            store.close_round(self.MODULE, receipt["entry_id"], receipt["id"])

    def domain_snapshot(self) -> dict[str, Any]:
        """返回本模块的状态统计与业务对象，供其他模块读取。"""
        rows = store.rows(self.MODULE)
        by_status = {
            status: sum(1 for row in rows if row.get("status") == status)
            for status in self.STATUS_ORDER
        }
        return {
            "module": self.MODULE,
            "entity": self.ENTITY,
            "artifact": f"{self.ENTITY}状态记录",
            "count": len(rows),
            "by_status": by_status,
            "abnormal": sum(1 for row in rows if row.get("abnormal")),
        }
