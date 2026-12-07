"""跨工作台接续：继续办理席、结案凭据校验与接续办理。

收件单位先在本方工作台开放继续办理席，联防结案入账后凭据随席位送达；
报送侧凭结案凭据接续本轮收件，凭据只服务同一次联防轮次的原收件单位。
"""
from __future__ import annotations

from typing import Any

from app.store import store

# 继续办理席登记的收件单位字段（报送档案的接收单位）。
RECEIVER_FIELD = "接收单位"


def _service_for(module: str):
    from app.services import service_for

    return service_for(module)


def open_seat(
    module: str,
    entry_id: int,
    source_module: str,
    source_entry_id: int,
) -> tuple[dict[str, Any] | None, str]:
    """为条目开放继续办理席，等待来源模块本轮结案凭据。重复开放返回原席位。"""
    service = _service_for(module)
    source = _service_for(source_module)
    if service is None or source is None:
        return None, f"未知业务模块：{source_module if service else module}"
    if not getattr(source, "ROUND_ACTION", None):
        return None, f"{source.ENTITY}不支持轮次结案接续"
    entry = service.get_entry(entry_id)
    if entry is None:
        return None, f"{service.ENTITY} {entry_id} 不存在或已归档"
    if source.get_entry(source_entry_id) is None:
        return None, f"{source.ENTITY} {source_entry_id} 不存在或已归档"
    receiver = str(entry.get(RECEIVER_FIELD) or "").strip()
    if not receiver:
        return None, f"该记录缺少{RECEIVER_FIELD}，无法开放继续办理席"
    seat, created = store.open_seat(
        module, entry_id, source_module, source_entry_id, receiver)
    if not created:
        return seat, "继续办理席已开放，无需重复登记"
    return seat, f"继续办理席已开放：等待{source.ENTITY} {source_entry_id} 本轮结案凭据"


def continue_with_credential(
    module: str,
    entry_id: int,
    credential: str,
    action: str,
) -> tuple[dict[str, Any] | None, str]:
    """凭结案凭据在本条目上接续办理；重复转办回放出首次入账的办理回执。"""
    service = _service_for(module)
    if service is None:
        return None, f"未知业务模块：{module}"
    seat = store.seat_by_credential(credential)
    if seat is None:
        return None, "结案凭据无效或已过期"
    if seat["module"] != module or seat["entry_id"] != entry_id:
        return None, "该结案凭据不属于本条记录，无法接续办理"
    entry = service.get_entry(entry_id)
    if entry is None:
        return None, f"{service.ENTITY} {entry_id} 不存在或已归档"
    receiver = str(entry.get(RECEIVER_FIELD) or "").strip()
    if not receiver or receiver != seat["receiver"]:
        return None, "结案凭据仅支持同一次联防轮次的原收件单位"
    if seat["status"] == "consumed":
        receipt = store.receipt_by_credential(credential)
        if receipt is not None and receipt["action"] == action:
            return receipt["entry"], receipt["message"]
        return None, "该结案凭据已完成接续，不能重复办理"
    entry_after, message, receipt = service.run_action_with_receipt(
        entry_id, action, via_credential=credential)
    if entry_after is None:
        return None, message
    store.consume_seat(seat["id"], receipt["id"])
    return entry_after, message
