
import { useCallback, useEffect, useState } from 'react'
import { Menu, Settings as SettingsIcon } from 'lucide-react'

import Sidebar from './components/Sidebar.jsx'
import TaskDetails from './components/TaskDetails.jsx'
import EmptyState from './components/EmptyState.jsx'
import Overview from './pages/Overview.jsx'
import TaskHistory from './pages/TaskHistory.jsx'
import Notes from './pages/Notes.jsx'
import Scripts from './pages/Scripts.jsx'
import * as api from './services/api.js'

export default function App() {
  const [page, setPage] = useState('overview')
  const [tasks, setTasks] = useState([])
  const [notes, setNotes] = useState([])
  const [scripts, setScripts] = useState([])
  const [selectedTaskId, setSelectedTaskId] = useState(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const [focusKey, setFocusKey] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refreshTasks = useCallback(async () => {
    const data = await api.getTasks()
    setTasks(data)
  }, [])

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true)
        setError('')

        const [taskData, noteData, scriptData] = await Promise.all([
          api.getTasks(),
          api.getNotes(),
          api.getScripts()
        ])

        setTasks(taskData)
        setNotes(noteData)
        setScripts(scriptData)

      } catch (err) {
        setError(err.message || 'Could not connect to the backend.')
      } finally {
        setLoading(false)
      }
    }

    loadData()
  }, [])

  const navigate = useCallback((id) => {
    setPage(id)
    setMenuOpen(false)
  }, [])

  const newTask = () => {
    navigate('overview')
    setFocusKey((k) => k + 1)
  }

  const createTask = async (description) => {
    if (!description.trim()) return

    setError('')

    try {
      await api.createTask(description)
      await refreshTasks()
    } catch (err) {
      setError(err.message || 'Task execution failed.')
      throw err
    }
  }

  const createNote = async (data) => {
    const note = await api.createNote(data)
    setNotes((prev) => [note, ...prev])
  }

  const selectTask = (task) => {
    setSelectedTaskId(task.id)
  }

  return (
    <div className="min-h-screen lg:flex">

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
          onNewTask={newTask}
        />
      </aside>

      <main className="min-w-0 flex-1 px-4 py-8 sm:px-8 sm:py-12">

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
            {page === 'overview' && (
              <Overview
                tasks={tasks}
                onCreateTask={createTask}
                onRefreshTasks={refreshTasks}
                onSelectTask={selectTask}
                onNavigate={navigate}
                focusKey={focusKey}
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
