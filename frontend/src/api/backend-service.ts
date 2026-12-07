import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type {
  ActionResult,
  ContinuationSeat,
  EntryRow,
  OverviewResult,
  PageResult,
  Receipt,
} from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters)
  query.set('size', '200')
  const items: EntryRow[] = []
  for (let page = 1; ; page++) {
    query.set('page', String(page))
    const response = await request(`/api/${key}?${query}`)
    if (!response.ok) throw new Error('业务数据读取失败')
    const result: PageResult = await response.json()
    items.push(...result.items)
    if (!result.items.length || items.length >= result.total) {
      return { ...result, items, total: items.length }
    }
  }
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
  return await response.json()
}

export async function listReceipts(key: string, id: number): Promise<Receipt[]> {
  const response = await request(`/api/${key}/${id}/receipts`)
  if (!response.ok) throw new Error('办理回执读取失败')
  const result = await response.json()
  return result.items
}

export async function listSeats(key: string, id: number): Promise<ContinuationSeat[]> {
  const response = await request(`/api/${key}/${id}/continuation-seats`)
  if (!response.ok) throw new Error('继续办理席读取失败')
  const result = await response.json()
  return result.items
}

export async function openSeat(
  key: string,
  id: number,
  sourceModule: string,
  sourceEntryId: number,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/continuation-seats`, {
    method: 'POST',
    body: JSON.stringify({ source_module: sourceModule, source_entry_id: sourceEntryId }),
  })
  return await response.json()
}

export async function continueWithCredential(
  key: string,
  id: number,
  credential: string,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/continuation`, {
    method: 'POST',
    body: JSON.stringify({ credential, action }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}
