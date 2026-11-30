const STATUS = {
  running: { label: 'Running', dot: 'bg-blue-500 animate-pulse' },
  completed: { label: 'Completed', dot: 'bg-emerald-500' },
  partial: { label: 'Partially Completed', dot: 'bg-amber-500' },
  failed: { label: 'Failed', dot: 'bg-red-500' },
}

export default function StatusIndicator({ status }) {
  const s = STATUS[status] ?? STATUS.running
  return (
    <span className="inline-flex items-center gap-1.5 text-xs text-muted whitespace-nowrap">
      <span className={`h-1.5 w-1.5 rounded-full ${s.dot}`} />
      {s.label}
    </span>
  )
}
