import { ListChecks } from 'lucide-react'
import TaskItem from './TaskItem.jsx'
import EmptyState from './EmptyState.jsx'

export default function TaskList({ tasks, onSelect, showId = false }) {
  if (tasks.length === 0) {
    return (
      <EmptyState
        icon={ListChecks}
        title="No tasks yet"
        description="Tasks you submit will appear here."
      />
    )
  }
  return (
    <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line bg-white">
      {tasks.map((task) => (
        <TaskItem key={task.id} task={task} showId={showId} onSelect={onSelect} />
      ))}
    </ul>
  )
}
