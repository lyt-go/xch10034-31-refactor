/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
  /** 是否提供办理回执查询（办结入账后回包迟到也能取回）。 */
  receipts?: boolean
  /** 跨工作台接续配置：仅报送类模块开放继续办理席。 */
  continuation?: {
    sourceModule: string
    sourceName: string
    continueActions: string[]
  }
}

export type Receipt = {
  id: number
  module: string
  entry_id: number
  action: string
  message: string
  status_after: string | null
  round_seq: number | null
  credential: string | null
  created_at: string
}

export type ContinuationSeat = {
  id: number
  module: string
  entry_id: number
  source_module: string
  source_entry_id: number
  receiver: string
  status: 'open' | 'consumed'
  credential: string | null
  created_at: string
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}
