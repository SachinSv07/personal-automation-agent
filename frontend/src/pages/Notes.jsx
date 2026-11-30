import { useState } from 'react'
import { Plus, StickyNote } from 'lucide-react'
import EmptyState from '../components/EmptyState.jsx'
import Modal from '../components/Modal.jsx'
import { formatDate } from '../utils/format.js'

export default function Notes({ notes, onCreateNote }) {
  const [open, setOpen] = useState(false)
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')

  const close = () => {
    setOpen(false)
    setTitle('')
    setContent('')
  }

  const save = async (e) => {
    e.preventDefault()
    if (!title.trim()) return
    await onCreateNote({ title: title.trim(), content: content.trim() })
    close()
  }

  const createButton = (
    <button
      onClick={() => setOpen(true)}
      className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-indigo-700"
    >
      <Plus className="h-4 w-4" />
      New note
    </button>
  )

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-xl font-semibold tracking-tight">Notes</h1>
        {notes.length > 0 && createButton}
      </div>

      {notes.length === 0 ? (
        <EmptyState icon={StickyNote} title="No notes yet" description="Create a note the agent can use later." action={createButton} />
      ) : (
        <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line bg-white">
          {notes.map((n) => (
            <li key={n.id} className="px-4 py-3">
              <div className="flex items-baseline justify-between gap-4">
                <h2 className="text-sm font-medium">{n.title}</h2>
                <span className="shrink-0 text-xs text-muted">{formatDate(n.createdAt)}</span>
              </div>
              <p className="mt-1 line-clamp-2 text-sm text-muted">{n.content}</p>
            </li>
          ))}
        </ul>
      )}

      {open && (
        <Modal
          title="New note"
          onClose={close}
          footer={
            <>
              <button onClick={close} className="rounded-md px-3 py-1.5 text-sm text-muted hover:bg-canvas">
                Cancel
              </button>
              <button
                form="note-form"
                type="submit"
                disabled={!title.trim()}
                className="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-40"
              >
                Save note
              </button>
            </>
          }
        >
          <form id="note-form" onSubmit={save} className="space-y-3">
            <input
              autoFocus
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Title"
              className="w-full rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent"
            />
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={8}
              placeholder="Write your note..."
              className="w-full resize-none rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent"
            />
          </form>
        </Modal>
      )}
    </div>
  )
}
