import { useState } from 'react'
import { ScrollText } from 'lucide-react'
import EmptyState from '../components/EmptyState.jsx'
import Modal from '../components/Modal.jsx'
import { formatDate } from '../utils/format.js'

export default function Scripts({ scripts }) {
  const [selected, setSelected] = useState(null)

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-xl font-semibold tracking-tight">Scripts</h1>
      <p className="mb-6 mt-1 text-sm text-muted">Select a script to read it in full.</p>

      {scripts.length === 0 ? (
        <EmptyState icon={ScrollText} title="No scripts yet" description="Scripts the agent generates from your notes will show up here." />
      ) : (
        <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line bg-white">
          {scripts.map((s) => (
            <li key={s.id}>
              <button onClick={() => setSelected(s)} className="block w-full px-4 py-3 text-left transition-colors hover:bg-canvas">
                <div className="flex items-baseline justify-between gap-4">
                  <span className="text-sm font-medium">
                    {s.title} <span className="ml-1 text-xs font-normal text-muted">v{s.version}</span>
                  </span>
                  <span className="shrink-0 text-xs text-muted">{formatDate(s.createdAt)}</span>
                </div>
                <p className="mt-1 line-clamp-2 text-sm text-muted">{s.content}</p>
              </button>
            </li>
          ))}
        </ul>
      )}

      {selected && (
        <Modal title={`${selected.title} (v${selected.version})`} onClose={() => setSelected(null)}>
          <p className="mb-3 text-xs text-muted">Created {formatDate(selected.createdAt)}</p>
          <p className="whitespace-pre-wrap text-[15px] leading-relaxed">{selected.content}</p>
        </Modal>
      )}
    </div>
  )
}
