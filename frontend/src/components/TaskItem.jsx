import StatusIndicator from './StatusIndicator.jsx'
import { formatDateTime } from '../utils/format.js'

export default function TaskItem({ task, showId, onSelect }) {
  return (
    <li>
      <button
        onClick={() => onSelect(task)}
        className="flex w-full flex-col gap-1 px-4 py-3 text-left transition-colors hover:bg-canvas sm:flex-row sm:items-center sm:gap-4"
      >
        {showId && <span className="w-16 shrink-0 font-mono text-xs text-muted">{task.id}</span>}
        <span className="min-w-0 flex-1 truncate text-sm">{task.description}</span>
        <span className="text-xs text-muted sm:w-28 sm:text-right">{formatDateTime(task.createdAt)}</span>
        <span className="sm:flex sm:w-40 sm:justify-end">
          <StatusIndicator status={task.status} />
        </span>
      </button>
    </li>
  )
}
