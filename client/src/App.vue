<template>
  <div class="app">
    <header class="top-nav">
      <div class="nav-container">
        <div class="logo">
          <h1>{{ t('nav.companyName') }}</h1>
          <span class="subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <nav class="nav-tabs">
          <router-link to="/" :class="{ active: $route.path === '/' }">
            {{ t('nav.overview') }}
          </router-link>
          <router-link to="/inventory" :class="{ active: $route.path === '/inventory' }">
            {{ t('nav.inventory') }}
          </router-link>
          <router-link to="/orders" :class="{ active: $route.path === '/orders' }">
            {{ t('nav.orders') }}
          </router-link>
          <router-link to="/spending" :class="{ active: $route.path === '/spending' }">
            {{ t('nav.finance') }}
          </router-link>
          <router-link to="/demand" :class="{ active: $route.path === '/demand' }">
            {{ t('nav.demandForecast') }}
          </router-link>
          <router-link to="/restocking" :class="{ active: $route.path === '/restocking' }">
            {{ t('nav.restocking') }}
          </router-link>
          <router-link to="/reports" :class="{ active: $route.path === '/reports' }">
            Reports
          </router-link>
        </nav>
        <LanguageSwitcher />
        <ThemeToggle />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </header>
    <FilterBar />
    <main class="main-content">
      <router-view />
    </main>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />

    <!-- :key changes on every tab switch so the animation restarts if the user clicks another tab mid-animation -->
    <ClaudeCelebration v-if="celebrationVisible" :key="celebrationKey" />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import ThemeToggle from './components/ThemeToggle.vue'
import ClaudeCelebration from './components/ClaudeCelebration.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    ThemeToggle,
    ClaudeCelebration
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    // Tab-switch celebration
    const route = useRoute()
    const celebrationVisible = ref(false)
    const celebrationKey = ref(0)
    let celebrationTimer = null

    watch(() => route.path, (newPath, oldPath) => {
      // main.js mounts the app after router.isReady(), so the initial navigation never
      // reaches this watcher (oldPath is never undefined; the check below is a safeguard).
      // newPath === oldPath means only query params changed (e.g. filters): not a tab switch.
      if (oldPath === undefined || newPath === oldPath) return

      // Cancel the pending hide, otherwise the previous timer would remove the
      // new animation early when the user switches tabs again mid-animation.
      clearTimeout(celebrationTimer)
      celebrationKey.value++
      celebrationVisible.value = true
      celebrationTimer = setTimeout(() => {
        celebrationVisible.value = false
      }, 2000)
    })

    onBeforeUnmount(() => clearTimeout(celebrationTimer))

    onMounted(loadTasks)

    return {
      t,
      celebrationVisible,
      celebrationKey,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/*
 * Design tokens. Light values are the original hardcoded colors (light mode is unchanged).
 * Dark values are applied when useTheme / the inline script in index.html sets data-theme="dark".
 * Series/data colors (#10b981, #3b82f6, #f59e0b, #ef4444 ...) are intentionally not tokenized:
 * they stay readable on both backgrounds.
 */
:root {
  color-scheme: light;

  /* Surfaces */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-subtle: #f8fafc;
  --color-surface-muted: #f1f5f9;
  --color-track: #e2e8f0;
  --color-track-hover: #cbd5e1;
  --color-disabled-bg: #94a3b8;
  --color-overlay: rgba(0, 0, 0, 0.5);

  /* Borders */
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-border-subtle: #f1f5f9;
  --color-border-hover: #94a3b8;
  --color-focus: #3b82f6;

  /* Text */
  --color-text-strong: #0f172a;
  --color-text: #1e293b;
  --color-text-body: #334155;
  --color-text-secondary: #475569;
  --color-text-muted: #64748b;
  --color-text-faint: #94a3b8;
  --color-primary-text: #2563eb;
  --color-link: #3b82f6;

  /* Status foregrounds on neutral surfaces */
  --color-danger: #dc2626;
  --color-success: #059669;
  --color-success-alt: #16a34a;
  --color-orange: #ea580c;

  /* Status badges: background + text pairs */
  --color-success-bg: #d1fae5;
  --color-success-text: #065f46;
  --color-warning-bg: #fed7aa;
  --color-warning-text: #92400e;
  --color-danger-bg: #fecaca;
  --color-danger-text: #991b1b;
  --color-info-bg: #dbeafe;
  --color-info-text: #1e40af;
  --color-indigo-bg: #e0e7ff;
  --color-indigo-text: #3730a3;
  --color-success-bg-light: #dcfce7;
  --color-success-text-dark: #166534;
  --color-amber-bg: #fef3c7;
  --color-danger-bg-light: #fee2e2;

  /* Tinted card backgrounds */
  --color-primary-soft: #eff6ff;
  --color-danger-soft: #fef2f2;
  --color-warning-soft: #fffbeb;
  --color-success-soft: #f0fdf4;
  --color-purple-soft: #f5f3ff;

  /* Tinted card borders */
  --color-danger-border: #fecaca;
  --color-warning-border: #fed7aa;
  --color-amber-border: #fcd34d;
  --color-success-border: #bbf7d0;
  --color-success-border-strong: #86efac;
  --color-success-border-mint: #a7f3d0;
  --color-info-border: #bfdbfe;
  --color-info-border-strong: #93c5fd;
  --color-purple-border: #c4b5fd;

  /* Data series that is near-black in light mode and must invert in dark (Spending revenue) */
  --color-series-neutral: #0f172a;
}

[data-theme="dark"] {
  color-scheme: dark; /* native controls, scrollbars and autofill follow the theme */

  --color-bg: #0f172a;
  --color-surface: #1e293b;
  --color-surface-subtle: #172033;
  --color-surface-muted: #273449;
  --color-track: #334155;
  --color-track-hover: #475569;
  --color-disabled-bg: #475569;
  --color-overlay: rgba(0, 0, 0, 0.65);

  --color-border: #334155;
  --color-border-strong: #475569;
  --color-border-subtle: #263246;
  --color-border-hover: #64748b;
  --color-focus: #60a5fa;

  --color-text-strong: #f1f5f9;
  --color-text: #e2e8f0;
  --color-text-body: #cbd5e1;
  --color-text-secondary: #b4c0d1;
  --color-text-muted: #94a3b8;
  --color-text-faint: #7f8da3;
  --color-primary-text: #60a5fa;
  --color-link: #60a5fa;

  --color-danger: #f87171;
  --color-success: #34d399;
  --color-success-alt: #4ade80;
  --color-orange: #fb923c;

  /* Translucent tints over the dark surface; light text keeps contrast above 4.5:1 */
  --color-success-bg: rgba(16, 185, 129, 0.2);
  --color-success-text: #6ee7b7;
  --color-warning-bg: rgba(249, 115, 22, 0.2);
  --color-warning-text: #fdba74;
  --color-danger-bg: rgba(239, 68, 68, 0.2);
  --color-danger-text: #fca5a5;
  --color-info-bg: rgba(59, 130, 246, 0.22);
  --color-info-text: #93c5fd;
  --color-indigo-bg: rgba(99, 102, 241, 0.25);
  --color-indigo-text: #a5b4fc;
  --color-success-bg-light: rgba(34, 197, 94, 0.18);
  --color-success-text-dark: #86efac;
  --color-amber-bg: rgba(245, 158, 11, 0.2);
  --color-danger-bg-light: rgba(239, 68, 68, 0.18);

  --color-primary-soft: rgba(59, 130, 246, 0.15);
  --color-danger-soft: rgba(239, 68, 68, 0.1);
  --color-warning-soft: rgba(245, 158, 11, 0.1);
  --color-success-soft: rgba(34, 197, 94, 0.1);
  --color-purple-soft: rgba(139, 92, 246, 0.12);

  --color-danger-border: rgba(239, 68, 68, 0.4);
  --color-warning-border: rgba(249, 115, 22, 0.4);
  --color-amber-border: rgba(245, 158, 11, 0.4);
  --color-success-border: rgba(34, 197, 94, 0.4);
  --color-success-border-strong: rgba(34, 197, 94, 0.4);
  --color-success-border-mint: rgba(16, 185, 129, 0.4);
  --color-info-border: rgba(59, 130, 246, 0.4);
  --color-info-border-strong: rgba(96, 165, 250, 0.4);
  --color-purple-border: rgba(139, 92, 246, 0.4);

  --color-series-neutral: #e2e8f0;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.top-nav {
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-container {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 2rem;
  height: 70px;
}

.nav-container > .nav-tabs {
  margin-left: auto;
  margin-right: 1rem;
}

.nav-container > .language-switcher,
.nav-container > .theme-toggle {
  margin-right: 1rem;
}

.logo {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}

.logo h1 {
  font-size: 1.375rem;
  font-weight: 700;
  color: var(--color-text-strong);
  letter-spacing: -0.025em;
}

.subtitle {
  font-size: 0.813rem;
  color: var(--color-text-muted);
  font-weight: 400;
  padding-left: 0.75rem;
  border-left: 1px solid var(--color-border);
}

.nav-tabs {
  display: flex;
  gap: 0.25rem;
}

.nav-tabs a {
  padding: 0.625rem 1.25rem;
  color: var(--color-text-muted);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.938rem;
  border-radius: 6px;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tabs a:hover {
  color: var(--color-text-strong);
  background: var(--color-surface-muted);
}

.nav-tabs a.active {
  color: var(--color-primary-text);
  background: var(--color-primary-soft);
}

.nav-tabs a.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  right: 0;
  height: 2px;
  background: #2563eb;
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  padding: 1.5rem 2rem;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--color-text-strong);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: var(--color-surface);
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid var(--color-border);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--color-text-strong);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--color-orange);
}

.stat-card.success .stat-value {
  color: var(--color-success);
}

.stat-card.danger .stat-value {
  color: var(--color-danger);
}

.stat-card.info .stat-value {
  color: var(--color-primary-text);
}

.card {
  background: var(--color-surface);
  border-radius: 10px;
  padding: 1.25rem;
  border: 1px solid var(--color-border);
  margin-bottom: 1.25rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-text-strong);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-surface-subtle);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: var(--color-text-secondary);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--color-border-subtle);
  color: var(--color-text-body);
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-surface-subtle);
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: var(--color-success-bg);
  color: var(--color-success-text);
}

.badge.warning {
  background: var(--color-warning-bg);
  color: var(--color-warning-text);
}

.badge.danger {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.badge.info {
  background: var(--color-info-bg);
  color: var(--color-info-text);
}

.badge.increasing {
  background: var(--color-success-bg);
  color: var(--color-success-text);
}

.badge.decreasing {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.badge.stable {
  background: var(--color-indigo-bg);
  color: var(--color-indigo-text);
}

.badge.high {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.badge.medium {
  background: var(--color-warning-bg);
  color: var(--color-warning-text);
}

.badge.low {
  background: var(--color-info-bg);
  color: var(--color-info-text);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger-border);
  color: var(--color-danger-text);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
