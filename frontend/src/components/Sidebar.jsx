
import {
  Plus,
  MessageSquare,
  History,
  StickyNote,
  ScrollText,
  Settings,
  Workflow
} from 'lucide-react'

const NAV = [
  { id: 'overview', label: 'Chat', icon: MessageSquare },
  { id: 'history', label: 'Task History', icon: History },
  { id: 'notes', label: 'Notes', icon: StickyNote },
  { id: 'scripts', label: 'Scripts', icon: ScrollText },
]

function NavButton({ icon: Icon, label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`flex min-h-10 w-full items-center gap-2.5 rounded-md px-2.5 py-2 text-sm transition-colors ${
        active
          ? 'bg-canvas font-medium text-ink'
          : 'text-muted hover:bg-canvas hover:text-ink'
      }`}
    >
      <Icon className="h-4 w-4 shrink-0" />
      {label}
    </button>
  )
}

export default function Sidebar({
  page,
  onNavigate,
  onNewChat,
  onNewTask,
  conversations = [],
  selectedConversationId,
  onSelectConversation
}) {
  const handleNewChat = onNewChat || onNewTask

  return (
    <div className="flex h-full flex-col p-3">
      <div className="mb-4 flex items-center gap-2 px-2.5 py-1">
        <Workflow className="h-4 w-4 text-accent" />
        <span className="text-sm font-semibold">Automation Agent</span>
      </div>

      <button
        onClick={handleNewChat}
        className="mb-3 flex min-h-11 w-full items-center gap-2.5 rounded-md border border-line bg-white px-2.5 py-2 text-sm font-medium shadow-sm transition-colors hover:border-accent"
      >
        <Plus className="h-4 w-4 text-accent" />
        New Chat
      </button>

      <nav className="space-y-0.5">
        {NAV.map((item) => (
          <NavButton
            key={item.id}
            {...item}
            active={page === item.id}
            onClick={() => onNavigate(item.id)}
          />
        ))}
      </nav>

      <div className="mt-6 flex min-h-0 flex-1 flex-col">
        <p className="mb-2 shrink-0 px-2.5 text-xs font-medium uppercase tracking-wide text-muted">
          Recent conversations
        </p>

        <div className="chat-scrollbar min-h-0 flex-1 space-y-0.5 overflow-y-auto pr-1">
          {conversations.length === 0 ? (
            <p className="px-2.5 py-2 text-xs text-muted">
              No conversations yet.
            </p>
          ) : (
            conversations.map((conversation) => (
              <button
                key={conversation.id}
                onClick={() => onSelectConversation?.(conversation.id)}
                title={conversation.title}
                className={`w-full truncate rounded-md px-2.5 py-2 text-left text-sm transition-colors ${
                  String(selectedConversationId) === String(conversation.id)
                    ? 'bg-canvas font-medium text-ink'
                    : 'text-muted hover:bg-canvas hover:text-ink'
                }`}
              >
                <span className="block truncate">
                  {conversation.title || 'New conversation'}
                </span>
              </button>
            ))
          )}
        </div>
      </div>

      <div className="mt-3 border-t border-line pt-2">
        <NavButton
          icon={Settings}
          label="Settings"
          active={page === 'settings'}
          onClick={() => onNavigate('settings')}
        />
      </div>
    </div>
  )
}
