import { Plus, LayoutGrid, History, StickyNote, ScrollText, Settings, Workflow } from 'lucide-react'

const NAV = [
  { id: 'overview', label: 'Overview', icon: LayoutGrid },
  { id: 'history', label: 'Task History', icon: History },
  { id: 'notes', label: 'Notes', icon: StickyNote },
  { id: 'scripts', label: 'Scripts', icon: ScrollText },
]

function NavButton({ icon: Icon, label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`flex w-full items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm transition-colors ${
        active ? 'bg-canvas font-medium text-ink' : 'text-muted hover:bg-canvas hover:text-ink'
      }`}
    >
      <Icon className="h-4 w-4" />
      {label}
    </button>
  )
}

export default function Sidebar({ page, onNavigate, onNewTask }) {
  return (
    <div className="flex h-full flex-col p-3">
      <div className="mb-4 flex items-center gap-2 px-2.5 py-1">
        <Workflow className="h-4 w-4 text-accent" />
        <span className="text-sm font-semibold">Automation Agent</span>
      </div>

      <button
        onClick={onNewTask}
        className="mb-3 flex w-full items-center gap-2.5 rounded-md border border-line bg-white px-2.5 py-1.5 text-sm font-medium shadow-sm transition-colors hover:border-accent"
      >
        <Plus className="h-4 w-4 text-accent" />
        New Task
      </button>

      <nav className="space-y-0.5">
        {NAV.map((item) => (
          <NavButton key={item.id} {...item} active={page === item.id} onClick={() => onNavigate(item.id)} />
        ))}
      </nav>

      <div className="mt-auto">
        <NavButton icon={Settings} label="Settings" active={page === 'settings'} onClick={() => onNavigate('settings')} />
      </div>
    </div>
  )
}
