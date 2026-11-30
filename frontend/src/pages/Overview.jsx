
import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import {
  LoaderCircle,
  CheckCircle2,
  XCircle,
  Activity
} from 'lucide-react'

import TaskInput from '../components/TaskInput.jsx'
import TaskList from '../components/TaskList.jsx'
import { streamTask } from '../services/api.js'

const SUGGESTIONS = [
  'Read my saved scripts.',
  'Generate scripts from my notes.',
  'Create a new note.'
]

function getEventStatus(type) {
  if (type === 'tool_started') return 'running'
  if (type === 'tool_failed' || type === 'failed') return 'failed'
  return 'completed'
}

function getToolResultSummary(event) {
  const result = event.result
  const tool = event.tool

  if (result === undefined || result === null) {
    return event.detail || 'Action completed.'
  }

  if (Array.isArray(result)) {
    if (result.length === 0) {
      return 'No results found.'
    }

    const names = result.map((item) => {
      if (tool === 'read_notes') return item.title
      if (tool === 'read_scripts') return item.idea
      return item.title || item.name || item.id
    }).filter(Boolean)

    const itemType =
      tool === 'read_notes'
        ? 'notes'
        : tool === 'read_scripts'
          ? 'scripts'
          : 'items'

    const visibleNames = names.slice(0, 4)
    const remaining = names.length - visibleNames.length

    let summary = `Retrieved ${result.length} ${itemType}`

    if (visibleNames.length > 0) {
      summary += `:\n${visibleNames.map((name) => `• ${name}`).join('\n')}`
    }

    if (remaining > 0) {
      summary += `\n• And ${remaining} more`
    }

    return summary
  }

  if (typeof result === 'string') {
    return result
  }

  return event.detail || 'Action completed successfully.'
}

function ActivityItem({ event }) {
  const status = event.activityStatus

  const Icon =
    status === 'running'
      ? LoaderCircle
      : status === 'failed'
        ? XCircle
        : CheckCircle2

  const iconClass =
    status === 'running'
      ? 'animate-spin text-accent'
      : status === 'failed'
        ? 'text-red-500'
        : 'text-green-600'

  return (
    <div className="flex gap-3 py-2.5">
      <div className="mt-0.5 shrink-0">
        <Icon className={`h-4 w-4 ${iconClass}`} />
      </div>

      <div className="min-w-0">
        <p className="text-sm font-medium text-ink">
          {event.title}
        </p>

        {event.detail && (
          <p className="mt-0.5 whitespace-pre-wrap break-words text-xs leading-relaxed text-muted">
            {event.detail}
          </p>
        )}
      </div>
    </div>
  )
}

export default function Overview({
  tasks,
  onRefreshTasks,
  onSelectTask,
  onNavigate,
  focusKey
}) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [activities, setActivities] = useState([])
  const [finalResponse, setFinalResponse] = useState('')

  const handleProgress = (event) => {
    if (
      event.type === 'thinking' ||
      event.type === 'started' ||
      event.type === 'completed'
    ) {
      return
    }

    setActivities((previous) => {
      const updated = [...previous]

      if (event.type === 'tool_started') {
        updated.push({
          ...event,
          title: event.tool || event.title,
          detail: 'Executing...',
          activityStatus: 'running'
        })

        return updated
      }

      if (event.type === 'tool_completed') {
        const index = updated.findLastIndex(
          (item) =>
            item.type === 'tool_started' &&
            item.tool === event.tool &&
            item.activityStatus === 'running'
        )

        const completedEvent = {
          ...event,
          title: event.tool || event.title,
          detail: getToolResultSummary(event),
          activityStatus: 'completed'
        }

        if (index !== -1) {
          updated[index] = completedEvent
        } else {
          updated.push(completedEvent)
        }

        return updated
      }

      if (event.type === 'tool_failed' || event.type === 'failed') {
        const index = updated.findLastIndex(
          (item) =>
            item.tool === event.tool &&
            item.activityStatus === 'running'
        )

        if (index !== -1) {
          updated[index] = {
            ...event,
            title: event.tool || event.title,
            activityStatus: 'failed'
          }
        } else {
          updated.push({
            ...event,
            activityStatus: 'failed'
          })
        }
      }

      return updated
    })
  }

  const settleRunningEvents = (status) => {
    setActivities((previous) =>
      previous.map((event) =>
        event.activityStatus === 'running'
          ? { ...event, activityStatus: status }
          : event
      )
    )
  }

  const submit = async () => {
    const instruction = text.trim()

    if (!instruction || busy) return

    setBusy(true)
    setError('')
    setActivities([])
    setFinalResponse('')

    try {
      const result = await streamTask(instruction, handleProgress)

      setFinalResponse(result)
      settleRunningEvents('completed')

      await onRefreshTasks()

      setText('')
    } catch (err) {
      settleRunningEvents('failed')
      setError(err.message || 'Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  const taskFailed = activities.some(
    (event) => event.activityStatus === 'failed'
  )

  const taskStatus = busy
    ? 'In progress'
    : taskFailed
      ? 'Failed'
      : activities.length > 0
        ? 'Completed'
        : 'Finished'

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-2xl font-semibold tracking-tight">
        Good morning
      </h1>

      <p className="mt-1 text-muted">
        What would you like me to take care of?
      </p>

      <div className="mt-6">
        <TaskInput
          value={text}
          onChange={setText}
          onSubmit={submit}
          focusKey={focusKey}
          disabled={busy}
        />
      </div>

      {(busy || activities.length > 0) && (
        <div className="mt-5 rounded-lg border border-line bg-white p-4">
          <div className="flex items-center gap-2 border-b border-line pb-3">
            {busy ? (
              <LoaderCircle className="h-4 w-4 animate-spin text-accent" />
            ) : taskFailed ? (
              <XCircle className="h-4 w-4 text-red-500" />
            ) : (
              <Activity className="h-4 w-4 text-green-600" />
            )}

            <span className="text-sm font-medium">
              Task activity
            </span>

            <span className="ml-auto text-xs text-muted">
              {taskStatus}
            </span>
          </div>

          <div className="divide-y divide-line/60">
            {activities.map((event, index) => (
              <ActivityItem
                key={`${event.type}-${index}`}
                event={event}
              />
            ))}
          </div>

          {busy && (
            <div className="mt-2 flex items-center gap-2 text-xs text-muted">
              <LoaderCircle className="h-3 w-3 animate-spin" />
              Waiting for the next action...
            </div>
          )}

          {finalResponse && (
            <div className="mt-4 border-t border-line pt-3">
              <p className="mb-3 text-sm font-medium">
                Final response
              </p>

              <div className="prose prose-sm max-w-none break-words text-muted
                prose-headings:font-semibold prose-headings:text-ink
                prose-strong:text-ink
                prose-a:text-accent prose-a:underline
                prose-code:rounded prose-code:bg-gray-100
                prose-code:px-1 prose-code:py-0.5
                prose-pre:overflow-x-auto prose-pre:rounded-lg
                prose-pre:bg-gray-900 prose-pre:p-3
                prose-pre:text-white
                prose-table:block prose-table:overflow-x-auto
                prose-th:border prose-th:border-line
                prose-th:bg-gray-50 prose-th:p-2
                prose-td:border prose-td:border-line
                prose-td:p-2
                prose-li:my-0.5">

                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {finalResponse}
                </ReactMarkdown>

              </div>
            </div>
          )}
        </div>
      )}

      {error && (
        <p className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}

      {!busy && (
        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => setText(suggestion)}
              className="rounded-md border border-line bg-white px-2.5 py-1 text-xs text-muted transition-colors hover:border-accent hover:text-ink"
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}

      <div className="mb-3 mt-10 flex items-baseline justify-between">
        <h2 className="text-sm font-medium">Recent tasks</h2>

        <button
          onClick={() => onNavigate('history')}
          className="text-xs text-accent hover:underline"
        >
          View all
        </button>
      </div>

      <TaskList
        tasks={tasks.slice(0, 5)}
        onSelect={onSelectTask}
      />
    </div>
  )
}
