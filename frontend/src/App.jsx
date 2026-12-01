
import { useCallback, useEffect, useState } from 'react'
import { Menu, Settings as SettingsIcon } from 'lucide-react'

import Sidebar from './components/Sidebar.jsx'
import TaskDetails from './components/TaskDetails.jsx'
import EmptyState from './components/EmptyState.jsx'
import Chat from './pages/Chat.jsx'
import TaskHistory from './pages/TaskHistory.jsx'
import Notes from './pages/Notes.jsx'
import Scripts from './pages/Scripts.jsx'
import * as api from './services/api.js'

const SELECTED_CONVERSATION_KEY = 'automation-agent-selected-conversation'
const THEME_KEY = 'automation-agent-theme'

export default function App() {
  const [page, setPage] = useState('overview')
  const [theme, setTheme] = useState(() => (
    localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light'
  ))

  const [tasks, setTasks] = useState([])
  const [notes, setNotes] = useState([])
  const [scripts, setScripts] = useState([])

  const [conversations, setConversations] = useState([])
  const [selectedConversationId, setSelectedConversationId] = useState(null)

  const [selectedTaskId, setSelectedTaskId] = useState(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    localStorage.setItem(THEME_KEY, theme)
  }, [theme])

  const refreshTasks = useCallback(async () => {
    const data = await api.getTasks()
    setTasks(data)
  }, [])

  const refreshConversations = useCallback(async () => {
    const data = await api.getConversations()
    setConversations(data)
    return data
  }, [])

  // --------------------------------------------------
  // LOAD WORKSPACE
  // --------------------------------------------------

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true)
        setError('')

        const [
          taskData,
          noteData,
          scriptData,
          conversationData
        ] = await Promise.all([
          api.getTasks(),
          api.getNotes(),
          api.getScripts(),
          api.getConversations()
        ])

        setTasks(taskData)
        setNotes(noteData)
        setScripts(scriptData)

        let availableConversations = conversationData

        if (availableConversations.length === 0) {
          const conversation = await api.createConversation()
          availableConversations = [conversation]
        }

        setConversations(availableConversations)

        // Restore the previously selected conversation.
        const savedId = localStorage.getItem(
          SELECTED_CONVERSATION_KEY
        )

        const selectedConversation =
          availableConversations.find(
            (conversation) =>
              String(conversation.id) === String(savedId)
          ) || availableConversations[0]

        setSelectedConversationId(selectedConversation.id)

        localStorage.setItem(
          SELECTED_CONVERSATION_KEY,
          String(selectedConversation.id)
        )

      } catch (err) {
        setError(err.message || 'Could not connect to the backend.')
      } finally {
        setLoading(false)
      }
    }

    loadData()
  }, [])

  // --------------------------------------------------
  // NAVIGATION
  // --------------------------------------------------

  const navigate = useCallback((id) => {
    setPage(id)
    setMenuOpen(false)
  }, [])

  // --------------------------------------------------
  // NEW CHAT
  // --------------------------------------------------

  const newChat = async () => {
    try {
      setError('')

      const conversation = await api.createConversation()

      setConversations((previous) => [
        conversation,
        ...previous
      ])

      setSelectedConversationId(conversation.id)

      localStorage.setItem(
        SELECTED_CONVERSATION_KEY,
        String(conversation.id)
      )

      setPage('overview')
      setMenuOpen(false)
      setSelectedTaskId(null)

    } catch (err) {
      setError(err.message || 'Could not create a new conversation.')
    }
  }

  // --------------------------------------------------
  // SELECT EXISTING CHAT
  // --------------------------------------------------

  const selectConversation = (conversationId) => {
    setSelectedConversationId(conversationId)

    localStorage.setItem(
      SELECTED_CONVERSATION_KEY,
      String(conversationId)
    )

    setPage('overview')
    setMenuOpen(false)
    setSelectedTaskId(null)
    setError('')
  }

  // --------------------------------------------------
  // NOTES
  // --------------------------------------------------

  const createNote = async (data) => {
    const note = await api.createNote(data)
    setNotes((previous) => [note, ...previous])
  }

  // --------------------------------------------------
  // TASKS
  // --------------------------------------------------

  const selectTask = (task) => {
    setSelectedTaskId(task.id)
  }

  // --------------------------------------------------
  // UI
  // --------------------------------------------------

  return (
    <div className="min-h-screen lg:flex lg:h-screen lg:overflow-hidden">

      <header className="sticky top-0 z-30 flex items-center gap-2 border-b border-line bg-white px-3 py-2 lg:hidden">
        <button
          onClick={() => setMenuOpen(true)}
          aria-label="Open menu"
          className="rounded p-1.5 hover:bg-canvas"
        >
          <Menu className="h-5 w-5" />
        </button>

        <span className="text-sm font-semibold">
          Automation Agent
        </span>
      </header>

      {menuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/30 lg:hidden"
          onClick={() => setMenuOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 w-56 border-r border-line bg-white transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${
          menuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <Sidebar
          page={page}
          onNavigate={navigate}
          onNewChat={newChat}
          conversations={conversations}
          selectedConversationId={selectedConversationId}
          onSelectConversation={selectConversation}
        />
      </aside>

      <main className="min-w-0 flex-1 px-4 py-8 sm:px-8 sm:py-12 lg:flex lg:h-screen lg:flex-col lg:overflow-hidden">

        {error && (
          <div className="mx-auto mb-5 max-w-3xl rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="mx-auto max-w-2xl py-12 text-sm text-muted">
            Loading your workspace...
          </div>
        ) : (
          <>
            {page === 'overview' && selectedConversationId && (
              <Chat
                key={selectedConversationId}
                conversationId={selectedConversationId}
                theme={theme}
                onToggleTheme={() => setTheme((current) => current === 'dark' ? 'light' : 'dark')}
                onRefreshTasks={refreshTasks}
                onRefreshConversations={refreshConversations}
                onSelectTask={selectTask}
                onNavigate={navigate}
              />
            )}

            {page === 'history' && (
              <TaskHistory
                tasks={tasks}
                onSelectTask={selectTask}
                onRefreshTasks={refreshTasks}
              />
            )}

            {page === 'notes' && (
              <Notes
                notes={notes}
                onCreateNote={createNote}
              />
            )}

            {page === 'scripts' && (
              <Scripts scripts={scripts} />
            )}

            {page === 'settings' && (
              <div className="mx-auto max-w-2xl">
                <EmptyState
                  icon={SettingsIcon}
                  title="Settings"
                  description="Settings are a placeholder in this version."
                />
              </div>
            )}
          </>
        )}
      </main>

      {selectedTaskId && (
        <TaskDetails
          taskId={selectedTaskId}
          onClose={() => setSelectedTaskId(null)}
        />
      )}
    </div>
  )
}
