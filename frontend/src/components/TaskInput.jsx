import { useEffect, useRef } from 'react'
import { ArrowUp } from 'lucide-react'

export default function TaskInput({ value, onChange, onSubmit, focusKey, disabled }) {
  const ref = useRef(null)

  useEffect(() => {
    ref.current?.focus()
  }, [focusKey])

  const submit = () => {
    if (value.trim() && !disabled) onSubmit()
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="rounded-lg border border-line bg-white shadow-sm focus-within:border-accent">
      <textarea
        ref={ref}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        rows={4}
        placeholder="Tell me what you want me to do..."
        className="block w-full resize-none rounded-t-lg bg-transparent px-4 pt-3 text-[15px] leading-relaxed outline-none placeholder:text-muted/70"
      />
      <div className="flex items-center justify-between px-3 pb-3 pt-1">
        <span className="hidden text-xs text-muted sm:block">Enter to run, Shift + Enter for a new line</span>
        <button
          onClick={submit}
          disabled={!value.trim() || disabled}
          className="ml-auto inline-flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Run Task
          <ArrowUp className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  )
}
