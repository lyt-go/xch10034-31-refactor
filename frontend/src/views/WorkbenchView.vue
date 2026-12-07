<template>
  <section class="page" :data-module="meta.key">
    <header class="page-head">
      <div>
        <h2>{{ meta.name }}</h2>
        <p class="page-desc">{{ meta.desc }}</p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="open-create" type="button" @click="openCreate">
          登记{{ meta.entity }}
        </button>
        <button class="btn" data-testid="export" type="button" @click="exportRows">
          导出{{ meta.name }}清单
        </button>
      </div>
    </header>

    <div class="stat-row">
      <article v-for="item in stats" :key="item.label" class="stat-card">
        <span class="stat-label">{{ item.label }}</span>
        <strong class="stat-value">{{ item.value }}</strong>
      </article>
    </div>

    <p class="status-legend">
      <span v-for="item in statusSummary" :key="item.status" class="legend-item">
        {{ item.status }}：{{ item.count }}
      </span>
    </p>

    <form class="filter-bar" @submit.prevent="reload">
      <label v-for="field in filterFields" :key="field" class="filter-item">
        <span>{{ field }}</span>
        <input v-model="filters[field]" :data-testid="`filter-${field}`" :placeholder="`按${field}检索`" />
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
      <button class="btn ghost" data-testid="reset" type="button" @click="resetFilters">重置条件</button>
    </form>

    <div class="table-scroll"><table class="data-table">
      <thead>
        <tr>
          <th v-for="column in meta.fields" :key="column">{{ column }}</th>
          <th>当前状态</th>
          <th>可执行动作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="String(row.id)" :data-testid="`row-${row.id}`" :data-status="String(row.status)">
          <td v-for="column in meta.fields" :key="column">{{ row[column] ?? '—' }}</td>
          <td>{{ row.status }}</td>
          <td class="row-actions">
            <button
              v-for="action in meta.actions"
              :key="action"
              class="link"
              type="button"
              :data-testid="`action-${row.id}-${action}`"
              @click="runAction(action, row)"
            >
              {{ action }}
            </button>
            <button
              v-if="meta.receipts"
              class="link"
              type="button"
              :data-testid="`receipts-${row.id}`"
              @click="toggleReceipts(row)"
            >
              回执
            </button>
            <button
              v-if="meta.continuation"
              class="link"
              type="button"
              :data-testid="`seats-${row.id}`"
              @click="toggleSeats(row)"
            >
              办理席
            </button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="meta.fields.length + 2" class="empty-state">
            暂无{{ meta.name }}数据，可先登记{{ meta.entity }}
          </td>
        </tr>
      </tbody>
    </table></div>

    <div v-if="receiptRowId !== null" class="side-panel" data-testid="receipt-panel">
      <h3>办理回执：{{ meta.entity }} #{{ receiptRowId }}</h3>
      <ul class="panel-list">
        <li v-for="receipt in receipts" :key="receipt.id" :data-testid="`receipt-${receipt.id}`">
          <span>{{ receipt.created_at }} · {{ receipt.action }} · {{ receipt.message }}</span>
          <span v-if="receipt.round_seq" class="panel-tag">第 {{ receipt.round_seq }} 轮结案</span>
        </li>
        <li v-if="!receipts.length" class="panel-empty">暂无入账回执</li>
      </ul>
    </div>

    <div v-if="seatRowId !== null && meta.continuation" class="side-panel" data-testid="seat-panel">
      <h3>继续办理席：{{ meta.entity }} #{{ seatRowId }}</h3>
      <div class="seat-open">
        <label class="seat-source">
          <span>{{ meta.continuation.sourceName }}编号</span>
          <input v-model.number="seatSourceId" data-testid="seat-source-id" type="number" min="1" />
        </label>
        <button class="btn" data-testid="open-seat" type="button" @click="openSeatForRow">
          开放继续办理席
        </button>
      </div>
      <ul class="panel-list">
        <li v-for="seat in seats" :key="seat.id" :data-testid="`seat-${seat.id}`">
          <span>
            {{ meta.continuation.sourceName }} #{{ seat.source_entry_id }} · {{ seat.receiver }} ·
            {{ seat.status === 'open' ? '等待结案凭据' : '已接续' }}
          </span>
          <template v-if="seat.credential">
            <code class="panel-tag" :data-testid="`seat-credential-${seat.id}`">{{ seat.credential }}</code>
            <span v-if="seat.status === 'open'" class="seat-actions">
              <button
                v-for="action in meta.continuation.continueActions"
                :key="action"
                class="link"
                type="button"
                :data-testid="`continue-${seat.id}-${action}`"
                @click="continueWithSeat(seat, action)"
              >
                {{ action }}
              </button>
            </span>
          </template>
          <span v-else class="panel-empty">结案凭据未送达</span>
        </li>
        <li v-if="!seats.length" class="panel-empty">尚未开放继续办理席</li>
      </ul>
    </div>

    <div v-if="showCreate" class="modal-backdrop" data-testid="create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记{{ meta.entity }}</h3>
        <label v-for="field in meta.fields" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input v-model="createValues[field]" :data-testid="`create-${field}`" :required="meta.fields.slice(0, 3).includes(field)" />
        </label>
        <p v-if="createError" class="error-text" data-testid="create-error">{{ createError }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCreate = false">取消</button>
          <button class="btn primary" data-testid="submit-create" type="submit" :disabled="creating">
            {{ creating ? '提交中…' : '确认登记' }}
          </button>
        </div>
      </form>
    </div>

    <footer class="page-foot">
      <span>共 {{ total }} 条{{ meta.name }}记录</span>
      <span v-if="actionError" class="error-text" data-testid="action-error">{{ actionError }}</span>
      <span v-if="listError" class="error-text" data-testid="list-error">{{ listError }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  continueWithCredential,
  createEntry,
  downloadEntries,
  listEntries,
  listReceipts,
  listSeats,
  moduleMeta,
  openSeat,
  runAction as applyAction,
} from '@/api/backend-service'
import type { ContinuationSeat, EntryRow, Receipt } from '@/data/types'

const props = defineProps<{ moduleKey: string }>()
const meta = moduleMeta(props.moduleKey)
const rows = ref<EntryRow[]>([])
const total = ref(0)
const listError = ref('')
const actionError = ref('')
const createError = ref('')
const filters = ref<Record<string, string>>({})
const filterFields = meta.fields.slice(0, 3)
const showCreate = ref(false)
const creating = ref(false)
const createValues = ref<Record<string, string>>({})
const receiptRowId = ref<number | null>(null)
const receipts = ref<Receipt[]>([])
const seatRowId = ref<number | null>(null)
const seats = ref<ContinuationSeat[]>([])
const seatSourceId = ref(1)
const stats = computed(() => [
  { label: meta.metrics[0], value: total.value },
  { label: meta.metrics[1], value: rows.value.filter((row) => row.status === meta.statuses[1]).length },
  {
    label: meta.metrics[2],
    value: rows.value.filter((row) => row.status === (meta.statuses.includes('已确认') ? '已确认' : meta.statuses[meta.statuses.length - 1])).length,
  },
])
const statusSummary = computed(() =>
  meta.statuses.map((status) => ({
    status,
    count: rows.value.filter((row) => String(row.status) === status).length,
  })),
)

function resetFilters() {
  filters.value = {}
  void reload()
}

async function exportRows() {
  listError.value = ''
  try {
    await downloadEntries(meta.key, filters.value)
  } catch (error) {
    listError.value = error instanceof Error ? error.message : '导出失败'
  }
}

function openCreate() {
  createValues.value = Object.fromEntries(meta.fields.map((field) => [field, '']))
  createError.value = ''
  showCreate.value = true
}

async function submitCreate() {
  creating.value = true
  createError.value = ''
  try {
    const result = await createEntry(meta.key, createValues.value)
    if (!result.ok) throw new Error(result.message)
    showCreate.value = false
    await reload()
  } catch (error) {
    createError.value = error instanceof Error ? error.message : '登记失败'
  } finally {
    creating.value = false
  }
}

async function runAction(action: string, row: EntryRow) {
  actionError.value = ''
  try {
    const result = await applyAction(meta.key, Number(row.id), action)
    if (!result.ok) throw new Error(result.message)
    await reload()
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '操作失败'
  }
}

async function toggleReceipts(row: EntryRow) {
  const id = Number(row.id)
  if (receiptRowId.value === id) {
    receiptRowId.value = null
    return
  }
  actionError.value = ''
  try {
    receipts.value = await listReceipts(meta.key, id)
    receiptRowId.value = id
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '办理回执读取失败'
  }
}

async function toggleSeats(row: EntryRow) {
  const id = Number(row.id)
  if (seatRowId.value === id) {
    seatRowId.value = null
    return
  }
  seatRowId.value = id
  await refreshSeats()
}

async function refreshSeats() {
  if (seatRowId.value === null) return
  actionError.value = ''
  try {
    seats.value = await listSeats(meta.key, seatRowId.value)
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '继续办理席读取失败'
  }
}

async function openSeatForRow() {
  if (seatRowId.value === null || !meta.continuation) return
  actionError.value = ''
  try {
    const result = await openSeat(
      meta.key, seatRowId.value, meta.continuation.sourceModule, Number(seatSourceId.value) || 1)
    if (!result.ok) throw new Error(result.message)
    await refreshSeats()
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '继续办理席开放失败'
  }
}

async function continueWithSeat(seat: ContinuationSeat, action: string) {
  if (!seat.credential) return
  actionError.value = ''
  try {
    const result = await continueWithCredential(meta.key, seat.entry_id, seat.credential, action)
    if (!result.ok) throw new Error(result.message)
    await reload()
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : '接续办理失败'
  }
}

let requestNumber = 0
async function reload() {
  const current = ++requestNumber
  listError.value = ''
  try {
    const payload = await listEntries(meta.key, filters.value)
    if (current !== requestNumber) return
    rows.value = payload.items
    total.value = payload.total
    await refreshSeats()
  } catch (error) {
    if (current === requestNumber) listError.value = error instanceof Error ? error.message : '业务列表读取失败'
  }
}

onMounted(reload)
</script>
