
import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import StatusIndicator from './StatusIndicator.jsx'
import { getTaskDetails } from '../services/api.js'
import { formatDateTime } from '../utils/format.js'

export default function TaskDetails({ taskId, onClose }) {
  const [task, setTask] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    setTask(null)
    setError('')

    getTaskDetails(taskId)
      .then((t) => {
        if (active) setTask(t)
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load task.')
      })

    return () => {
      active = false
    }
  }, [taskId])

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
    }

    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const logs = task?.logs ?? []

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/30"
      onClick={onClose}
    >
      <aside
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-lg flex-col border-l border-line bg-white shadow-lg"
      >
        <div className="flex items-center justify-between border-b border-line px-5 py-3">
          <span className="font-mono text-xs text-muted">{taskId}</span>

          <button
            onClick={onClose}
            aria-label="Close"
            className="rounded p-1 text-muted hover:bg-canvas hover:text-ink"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {!task ? (
          <p className="p-5 text-sm text-muted">
            {error || 'Loading...'}
          </p>
        ) : (
          <div className="flex-1 space-y-6 overflow-y-auto p-5">
            <div>
              <h2 className="text-base font-semibold leading-snug">
                {task.description}
              </h2>

              <div className="mt-2 flex items-center gap-3 text-xs text-muted">
                <StatusIndicator status={task.status} />
                <span>{formatDateTime(task.createdAt)}</span>
              </div>
            </div>

            <section>
              <h3 className="mb-2 text-sm font-medium">Agent response</h3>

              <p className="rounded-md border border-line bg-canvas p-3 text-sm leading-relaxed whitespace-pre-wrap">
                {task.response || 'No response available.'}
              </p>
            </section>

            <section>
              <h3 className="mb-2 text-sm font-medium">
                Tool execution log
              </h3>

              {logs.length === 0 ? (
                <p className="text-sm text-muted">
                  No tool execution logs are available.
                </p>
              ) : (
                <ol className="space-y-2">
                  {logs.map((log, i) => (
                    <li
                      key={log.id ?? i}
                      className="rounded-md border border-line p-3"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-medium">
                          {log.tool}
                        </span>
                        <StatusIndicator status={log.status} />
                      </div>

                      <dl className="mt-2 space-y-1 text-xs">
                        <div className="flex gap-2">
                          <dt className="w-16 shrink-0 text-muted">
                            Arguments
                          </dt>
                          <dd className="min-w-0 break-words font-mono">
                            {typeof log.args === 'string'
                              ? log.args
                              : JSON.stringify(log.args ?? {})}
                          </dd>
                        </div>

                        <div className="flex gap-2">
                          <dt className="w-16 shrink-0 text-muted">
                            Result
                          </dt>
                          <dd className="min-w-0 break-words whitespace-pre-wrap">
                            {String(log.result ?? '')}
                          </dd>
                        </div>
                      </dl>
                    </li>
                  ))}
                </ol>
              )}
            </section>
          </div>
        )}
      </aside>
    </div>
  )
}
