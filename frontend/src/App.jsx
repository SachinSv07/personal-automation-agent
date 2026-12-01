
import { useCallback, useEffect, useState } from 'react'
import { Menu } from 'lucide-react'

import Sidebar from './components/Sidebar.jsx'
import TaskDetails from './components/TaskDetails.jsx'
import Chat from './pages/Chat.jsx'
import TaskHistory from './pages/TaskHistory.jsx'
import Notes from './pages/Notes.jsx'
import Scripts from './pages/Scripts.jsx'
import * as api from './services/api.js'
import { playKeySound } from './utils/typingSound.js'

const SELECTED_CONVERSATION_KEY = 'automation-agent-selected-conversation'
const THEME_KEY = 'automation-agent-theme'
const TYPING_SOUND_KEY = 'automation-agent-typing-sound'

export default function App() {
  const [page, setPage] = useState('overview')
  const [theme, setTheme] = useState(() => (
    localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light'
  ))
  const [typingSound, setTypingSound] = useState(() => (
    localStorage.getItem(TYPING_SOUND_KEY) !== 'false'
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

  useEffect(() => {
    localStorage.setItem(TYPING_SOUND_KEY, String(typingSound))
  }, [typingSound])

  const toggleTypingSound = useCallback(() => {
    setTypingSound((previous) => {
      const next = !previous
      if (next) playKeySound('Enter')
      return next
    })
  }, [])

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
    <div className={page === 'overview'
      ? 'flex h-dvh flex-col overflow-hidden lg:flex-row'
      : 'min-h-dvh lg:flex lg:h-dvh lg:overflow-hidden'}>

      <header className="sticky top-0 z-30 flex h-12 shrink-0 items-center gap-2 border-b border-line bg-white px-3 py-2 lg:hidden">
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

      <main className={page === 'overview'
        ? 'flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden px-3 py-3 sm:px-8 sm:py-12 lg:h-dvh'
        : 'min-w-0 flex-1 px-3 py-5 sm:px-8 sm:py-12 lg:flex lg:h-dvh lg:flex-col lg:overflow-hidden'}>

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
                soundEnabled={typingSound}
                onToggleSound={toggleTypingSound}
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
              <div className="mx-auto w-full max-w-3xl">
                <h1 className="mb-6 text-xl font-semibold tracking-tight text-ink">
                  Settings
                </h1>

                <div className="divide-y divide-line overflow-hidden rounded-lg border border-line bg-white">
                  <div className="flex items-center justify-between gap-4 px-5 py-4">
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-ink">
                        Typing sounds
                      </p>
                      <p className="mt-0.5 text-xs text-muted">
                        Play soft, subtle keystroke sounds while typing and receiving replies.
                      </p>
                    </div>

                    <div className="flex shrink-0 items-center gap-3">
                      {typingSound && (
                        <button
                          type="button"
                          onClick={() => playKeySound('a')}
                          className="rounded-md border border-line px-2.5 py-1 text-xs font-medium text-muted transition-colors hover:bg-canvas hover:text-ink"
                        >
                          Test
                        </button>
                      )}

                      <button
                        type="button"
                        role="switch"
                        aria-checked={typingSound}
                        aria-label="Toggle typing sounds"
                        onClick={toggleTypingSound}
                        className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors ${
                          typingSound ? 'bg-accent' : 'bg-gray-300 dark:bg-gray-600'
                        }`}
                      >
                        <span
                          className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                            typingSound ? 'translate-x-6' : 'translate-x-1'
                          }`}
                        />
                      </button>
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-4 px-5 py-4">
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-ink">
                        Dark mode
                      </p>
                      <p className="mt-0.5 text-xs text-muted">
                        Switch between light and dark workspace appearance.
                      </p>
                    </div>

                    <button
                      type="button"
                      role="switch"
                      aria-checked={theme === 'dark'}
                      aria-label="Toggle dark mode"
                      onClick={() => setTheme((current) => current === 'dark' ? 'light' : 'dark')}
                      className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors ${
                        theme === 'dark' ? 'bg-accent' : 'bg-gray-300 dark:bg-gray-600'
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                          theme === 'dark' ? 'translate-x-6' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </div>
                </div>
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
