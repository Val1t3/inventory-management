<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.subtitle') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div v-if="candidates.length === 0" class="card">
        <div class="empty-state">{{ t('restocking.noCandidates') }}</div>
      </div>

      <template v-else>
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.budget') }}</h3>
            <span class="budget-amount">{{ currencySymbol }}{{ formatAmount(budget) }}</span>
          </div>
          <div class="slider-row">
            <span class="slider-bound">{{ currencySymbol }}0</span>
            <input
              v-model.number="budget"
              type="range"
              class="budget-slider"
              :min="0"
              :max="maxBudget"
              :step="BUDGET_STEP"
              :style="{ '--fill': sliderFillPercent + '%' }"
              :aria-label="t('restocking.budget')"
            />
            <span class="slider-bound">{{ currencySymbol }}{{ formatAmount(maxBudget) }}</span>
          </div>
        </div>

        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-label">{{ t('restocking.budget') }}</div>
            <div class="stat-value">{{ currencySymbol }}{{ formatAmount(budget) }}</div>
          </div>
          <div class="stat-card info">
            <div class="stat-label">{{ t('restocking.recommendedTotal') }}</div>
            <div class="stat-value">{{ currencySymbol }}{{ formatAmount(recommendedTotal) }}</div>
          </div>
          <div class="stat-card success">
            <div class="stat-label">{{ t('restocking.remaining') }}</div>
            <div class="stat-value">{{ currencySymbol }}{{ formatAmount(remaining) }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">{{ t('restocking.itemsCount') }}</div>
            <div class="stat-value">{{ recommendation.length }}</div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ recommendation.length }})</h3>
            <button
              type="button"
              class="place-order-btn"
              :disabled="recommendation.length === 0 || submitting || successOrderNumber !== null"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
            </button>
          </div>

          <div v-if="successOrderNumber" class="success-message">
            {{ t('restocking.orderPlaced', { orderNumber: successOrderNumber }) }}
            <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
          </div>
          <div v-if="submitError" class="error">{{ submitError }}</div>

          <div v-if="recommendation.length === 0" class="empty-state">
            {{ t('restocking.noRecommendations') }}
          </div>
          <div v-else class="table-container">
            <table>
              <thead>
                <tr>
                  <th>{{ t('restocking.table.sku') }}</th>
                  <th>{{ t('restocking.table.itemName') }}</th>
                  <th>{{ t('restocking.table.trend') }}</th>
                  <th class="num">{{ t('restocking.table.quantity') }}</th>
                  <th class="num">{{ t('restocking.table.unitCost') }}</th>
                  <th class="num">{{ t('restocking.table.subtotal') }}</th>
                  <th class="num">{{ t('restocking.table.leadTime') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in recommendation" :key="item.sku">
                  <td><strong>{{ item.sku }}</strong></td>
                  <td>{{ translateProductName(item.name) }}</td>
                  <td>
                    <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                  </td>
                  <td class="num">{{ item.quantity }}</td>
                  <td class="num">{{ currencySymbol }}{{ formatAmount(item.unitCost, 2) }}</td>
                  <td class="num"><strong>{{ currencySymbol }}{{ formatAmount(item.subtotal, 2) }}</strong></td>
                  <td class="num">{{ item.leadTimeDays }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

// Slider granularity; also the rounding unit for the slider maximum.
const BUDGET_STEP = 1000

// Lower rank = ordered first.
const TREND_RANK = { increasing: 0, stable: 1, decreasing: 2 }

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName, currentLocale } = useI18n()

    // Same convention as the other views: amounts are USD in the data and only
    // the symbol changes with the locale (no conversion).
    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)

    const submitting = ref(false)
    const submitError = ref(null)
    const successOrderNumber = ref(null)

    const formatAmount = (value, decimals = 0) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return Number(value).toLocaleString(locale, {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
      })
    }

    // Money is handled in integer cents inside the algorithm to avoid float drift
    // (e.g. 0.1 + 0.2) when comparing a running total against the budget.
    const toCents = (amount) => Math.round(amount * 100)

    // Items worth restocking: the forecast exceeds current demand by `quantity` units.
    // Sorted by trend (increasing > stable > decreasing), then by gap descending.
    const candidates = computed(() => {
      return forecasts.value
        .map(f => ({
          sku: f.item_sku,
          name: f.item_name,
          trend: f.trend,
          quantity: Math.max(f.forecasted_demand - f.current_demand, 0),
          unitCost: f.unit_cost,
          leadTimeDays: f.lead_time_days
        }))
        .filter(c => c.quantity > 0 && c.unitCost > 0)
        .sort((a, b) => {
          const rankDiff = (TREND_RANK[a.trend] ?? 3) - (TREND_RANK[b.trend] ?? 3)
          return rankDiff !== 0 ? rankDiff : b.quantity - a.quantity
        })
    })

    // Cost of restocking every candidate in full, rounded up to the slider step
    // so the slider can reach the full-restock amount.
    const maxBudget = computed(() => {
      const totalCents = candidates.value.reduce((sum, c) => sum + c.quantity * toCents(c.unitCost), 0)
      return Math.ceil(totalCents / 100 / BUDGET_STEP) * BUDGET_STEP
    })

    // Greedy recommendation. Walk the priority-sorted candidates once:
    //  1. If the whole needed quantity fits in the remaining budget, take it all.
    //  2. Otherwise take a partial quantity, floor(remaining / unitCost), if that is > 0.
    //  3. Always continue with the next candidate, so cheaper items further down the
    //     list can still use whatever budget is left.
    // The total never exceeds the budget, which is what the backend validates.
    const recommendation = computed(() => {
      let remainingCents = toCents(budget.value)
      const picked = []

      for (const c of candidates.value) {
        const unitCents = toCents(c.unitCost)
        const quantity = Math.min(c.quantity, Math.floor(remainingCents / unitCents))
        if (quantity <= 0) continue

        remainingCents -= quantity * unitCents
        picked.push({ ...c, quantity, subtotal: (quantity * unitCents) / 100 })
      }

      return picked
    })

    const recommendedTotal = computed(() => {
      return recommendation.value.reduce((sum, item) => sum + toCents(item.subtotal), 0) / 100
    })

    const remaining = computed(() => (toCents(budget.value) - toCents(recommendedTotal.value)) / 100)

    // Fill percentage of the slider track (drawn via a CSS gradient).
    const sliderFillPercent = computed(() => {
      return maxBudget.value > 0 ? Math.min((budget.value / maxBudget.value) * 100, 100) : 0
    })

    // The previous confirmation/error no longer describes the new recommendation.
    watch(budget, () => {
      successOrderNumber.value = null
      submitError.value = null
    })

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()

        // Initial budget: half of the full-restock cost, snapped down to the slider step.
        // Set only once data has loaded (not reset on later renders).
        budget.value = Math.floor(maxBudget.value / 2 / BUDGET_STEP) * BUDGET_STEP
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (recommendation.value.length === 0 || submitting.value) return

      submitting.value = true
      submitError.value = null
      successOrderNumber.value = null

      try {
        const order = await api.createRestockOrder({
          budget: budget.value,
          items: recommendation.value.map(item => ({ sku: item.sku, quantity: item.quantity }))
        })
        successOrderNumber.value = order.order_number
      } catch (err) {
        // Server `detail` messages are English-only, so the UI shows a translated
        // message and the detail goes to the console for debugging.
        submitError.value = t('restocking.submitFailed')
        console.error('Failed to place restock order:', err.response?.data?.detail ?? err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      BUDGET_STEP,
      loading,
      error,
      budget,
      maxBudget,
      candidates,
      recommendation,
      recommendedTotal,
      remaining,
      sliderFillPercent,
      submitting,
      submitError,
      successOrderNumber,
      currencySymbol,
      formatAmount,
      translateProductName,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-amount {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text-strong);
}

.slider-row {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.slider-bound {
  font-size: 0.813rem;
  color: var(--color-text-muted);
  white-space: nowrap;
}

.budget-slider {
  flex: 1;
  height: 6px;
  border-radius: 3px;
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
  outline: none;
  /* --fill is set inline from the current budget */
  background: linear-gradient(to right, #2563eb var(--fill), var(--color-track) var(--fill));
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--color-surface);
  border: 2px solid #2563eb;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider::-moz-range-thumb {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--color-surface);
  border: 2px solid #2563eb;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider:focus-visible {
  outline: 2px solid #93c5fd;
  outline-offset: 4px;
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: var(--color-disabled-bg);
  cursor: not-allowed;
}

.success-message {
  background: var(--color-success-soft);
  border: 1px solid var(--color-success-border);
  color: var(--color-success-text-dark);
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.938rem;
}

.success-message a {
  color: var(--color-primary-text);
  font-weight: 600;
  margin-left: 0.5rem;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

th.num,
td.num {
  text-align: right;
}
</style>
