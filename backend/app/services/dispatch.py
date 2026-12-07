"""共用办理指令：从各模块服务骨架中提取收拢的办理分派。

联防结案后的报送接续、以及各模块原有的单独办理，都走同一套分派口径，
保证跨工作台接续与原地办理的状态流转一致。
"""
from __future__ import annotations

from typing import Any

from app.store import store


def dispatch_handling(service, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
    """办理分派：定位条目、校验动作口径、执行状态流转并返回办理结果。

    返回 (entry, message)；entry 为 None 表示办理被拒，message 为可读的办理口径。
    """
    entry = store.find(service.MODULE, entry_id)
    if entry is None:
        return None, f"{service.ENTITY} {entry_id} 不存在或已归档"
    target = service.ACTION_RULES.get(action)
    if target is None:
        return None, f"动作「{action}」不属于{service.MODULE}可执行范围"
    hold = service.ACTION_HOLD
    if hold and action == hold['action']:
        field = hold['match_field']
        if not entry.get(field):
            return None, f"缺少{field}，无法核验"
        if any(row.get(field) == entry[field] and row['status'] == hold['source_status']
               for row in store.rows(hold['source'])):
            return None, hold['message']
    entry["status"] = target
    entry["pending"] = target not in ("已确认", service.STATUS_ORDER[-1])
    entry["abnormal"] = action in service.NEGATIVE_ACTIONS
    return entry, f"{service.ENTITY}已{action}"
