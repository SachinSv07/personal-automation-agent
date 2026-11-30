
import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  Clock,
  CheckCircle2,
  XCircle,
  RefreshCw,
  CalendarClock
} from 'lucide-react'

import TaskList from '../components/TaskList.jsx'
import * as api from '../services/api.js'

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="rounded-xl border border-line bg-white p-4">
      <div className="flex items-center justify-between">
        <span className="text-sm text-muted">{label}</span>
        <Icon className={`h-5 w-5 ${color}`} />
      </div>
      <p className="mt-3 text-2xl font-semibold">{value}</p>
    </div>
  )
}

function formatDate(date) {
  if (!date) return 'Not available'

  const parsed = new Date(date)

  if (Number.isNaN(parsed.getTime())) return date

  return parsed.toLocaleString()
}

function StatusBadge({ status }) {
  const styles = {
    scheduled: 'bg-blue-50 text-blue-700',
    running: 'bg-amber-50 text-amber-700',
    completed: 'bg-green-50 text-green-700',
    failed: 'bg-red-50 text-red-700',
    cancelled: 'bg-gray-100 text-gray-600'
  }

  const label = status
    ? status.charAt(0).toUpperCase() + status.slice(1)
    : 'Unknown'

  return (
    <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${styles[status] || styles.cancelled}`}>
      {label}
    </span>
  )
}

export default function TaskHistory({
  tasks,
  onSelectTask,
  onRefreshTasks
}) {
  const [scheduledTasks, setScheduledTasks] = useState([])
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')

  const refreshData = useCallback(async (showLoading = false) => {
    try {
      if (showLoading) setRefreshing(true)

      setError('')

      const requests = [api.getScheduledTasks()]

      if (onRefreshTasks) {
        requests.push(onRefreshTasks())
      }

      const [scheduledData] = await Promise.all(requests)

      setScheduledTasks(scheduledData)
    } catch (err) {
      setError(err.message || 'Could not refresh task data.')
    } finally {
      setRefreshing(false)
    }
  }, [onRefreshTasks])

  useEffect(() => {
    refreshData()

    const interval = setInterval(() => {
      refreshData()
    }, 5000)

    return () => clearInterval(interval)
  }, [refreshData])

  const runningCount = tasks.filter(
    (task) => task.status === 'running'
  ).length

  const completedCount = tasks.filter(
    (task) => task.status === 'completed'
  ).length

  const failedCount = tasks.filter(
    (task) => task.status === 'failed'
  ).length

  const scheduledCount = scheduledTasks.filter(
    (task) => task.status === 'scheduled'
  ).length

  return (
    <div className="mx-auto max-w-5xl">

      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">
            Task Monitor
          </h1>
          <p className="mt-1 text-sm text-muted">
            Monitor executions and scheduled tasks.
          </p>
        </div>

        <button
          onClick={() => refreshData(true)}
          disabled={refreshing}
          className="flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-sm hover:bg-canvas disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="mb-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="mb-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard
          icon={Activity}
          label="Total executions"
          value={tasks.length}
          color="text-gray-500"
        />

        <StatCard
          icon={Clock}
          label="Running"
          value={runningCount}
          color="text-amber-600"
        />

        <StatCard
          icon={CheckCircle2}
          label="Completed"
          value={completedCount}
          color="text-green-600"
        />

        <StatCard
          icon={XCircle}
          label="Failed"
          value={failedCount}
          color="text-red-600"
        />
      </div>

      <section className="mb-10">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold">
              Execution History
            </h2>
            <p className="mt-1 text-sm text-muted">
              Previously executed agent tasks.
            </p>
          </div>

          <span className="text-sm text-muted">
            {tasks.length} tasks
          </span>
        </div>

        <TaskList
          tasks={tasks}
          onSelect={onSelectTask}
          showId
        />
      </section>

      <section>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold">
              Scheduled Tasks
            </h2>
            <p className="mt-1 text-sm text-muted">
              Tasks waiting for their scheduled execution time.
            </p>
          </div>

          <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
            {scheduledCount} pending
          </span>
        </div>

        {scheduledTasks.length === 0 ? (
          <div className="rounded-xl border border-dashed border-line p-8 text-center">
            <CalendarClock className="mx-auto mb-3 h-7 w-7 text-muted" />
            <p className="text-sm font-medium">
              No scheduled tasks
            </p>
            <p className="mt-1 text-xs text-muted">
              Tasks you schedule will appear here.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {scheduledTasks.map((task) => (
              <div
                key={task.id}
                className="rounded-xl border border-line bg-white p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="break-words text-sm font-medium">
                      {task.instruction}
                    </p>

                    <div className="mt-3 space-y-1.5 text-xs text-muted">
                      <p>
                        Scheduled: {formatDate(task.scheduledAt)}
                      </p>

                      <p>
                        Created: {formatDate(task.createdAt)}
                      </p>

                      {task.completedAt && (
                        <p>
                          Finished: {formatDate(task.completedAt)}
                        </p>
                      )}
                    </div>
                  </div>

                  <StatusBadge status={task.status} />
                </div>

                {task.result && (
                  <div className="mt-3 border-t border-line pt-3">
                    <p className="mb-1 text-xs font-medium text-muted">
                      Result
                    </p>
                    <p className="whitespace-pre-wrap break-words text-sm text-gray-700">
                      {task.result}
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <p className="mt-6 text-center text-xs text-muted">
        Automatically refreshes every 5 seconds.
      </p>
    </div>
  )
}
