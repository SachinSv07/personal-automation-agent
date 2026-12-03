
import { useCallback, useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import {
  LoaderCircle,
  CheckCircle2,
  XCircle,
  Bot,
  User,
  Activity,
  Square,
  Moon,
  Sun,
  Volume2,
  VolumeX,
  ArrowUp,
  Paperclip,
  FileText,
  X
} from 'lucide-react'

import {
  getConversation,
  streamConversationMessage,
  stopConversation,
  respondToMcpApproval
} from '../services/api.js'
import { playKeySound, playStreamTick } from '../utils/typingSound.js'

const NON_TYPING_KEYS = new Set([
  'Shift',
  'Control',
  'Alt',
  'Meta',
  'CapsLock',
  'Escape',
  'Tab',
  'ArrowUp',
  'ArrowDown',
  'ArrowLeft',
  'ArrowRight',
  'Home',
  'End',
  'PageUp',
  'PageDown',
  'Insert'
])

const SUGGESTIONS = [
  'Read my saved notes.',
  'Find the latest updates about AI.',
  'Help me organize my tasks.'
]

const MAX_ATTACHMENTS = 5
const MAX_FILE_BYTES = 5 * 1024 * 1024
const ATTACHMENT_ACCEPT = '.txt,.md,.csv,.json,.pdf,.docx'

function cleanMessage(content) {
  if (typeof content !== 'string') return ''

  return content.replace(/^CLARIFICATION:\s*/i, '').trim()
}

function getVisibleMessages(data) {
  const messages =
    data.messages ||
    data.conversation?.messages ||
    []

  return messages
    .filter((message) => {
      if (!['user', 'assistant'].includes(message.role)) {
        return false
      }

      if (message.tool_calls?.length) {
        return false
      }

      return typeof message.content === 'string' && message.content.trim()
    })
    .map((message, index) => ({
      id: message.id || `${message.role}-${index}`,
      role: message.role,
      content: cleanMessage(message.content)
    }))
    .filter((message) => message.content)
}

function getActivityDetail(value) {
  if (value === null || value === undefined) return ''

  if (typeof value === 'string') return value

  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

function getPersistedActivities(data) {
  const records = data.activities || []

  return records.map((item) => {
    const status = String(item.status || '').toLowerCase()
    const failed = status === 'failed' || status === 'blocked'
    const running = status === 'running'
    const result = item.result
    const detail = failed
      ? typeof result === 'object' && result?.error
        ? String(result.error)
        : getActivityDetail(result) || 'The action failed.'
      : typeof result === 'object' && result?.message
        ? String(result.message)
        : 'Action completed.'

    return {
      id: item.id,
      tool: item.tool,
      title: item.tool || 'Agent action',
      detail: detail.slice(0, 500),
      activityStatus: running ? 'running' : failed ? 'failed' : 'completed',
      persisted: true
    }
  })
}

function ActivityItem({ event }) {
  const failed = event.activityStatus === 'failed'
  const running = event.activityStatus === 'running'

  const Icon = running
    ? LoaderCircle
    : failed
      ? XCircle
      : CheckCircle2

  const iconClass = running
    ? 'animate-spin text-accent'
    : failed
      ? 'text-red-500'
      : 'text-green-600'

  return (
    <div className="flex gap-3 py-2">
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${iconClass}`} />

      <div className="min-w-0">
        <p className="text-sm font-medium text-ink">
          {event.title}
        </p>

        {event.detail && (
          <p className="mt-0.5 whitespace-pre-wrap break-words text-xs leading-relaxed text-muted">
            {event.detail}
          </p>
        )}
      </div>
    </div>
  )
}

function ChatMessage({ message }) {
  const isUser = message.role === 'user'

  return (
    <div className={`flex gap-4 md:gap-5 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="mt-2 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-canvas">
          <Bot className="h-4 w-4 text-accent" />
        </div>
      )}

      <div
        className={`min-w-0 max-w-[88%] ${
          isUser
            ? 'rounded-2xl bg-gray-100 px-5 py-3.5 text-ink'
            : 'bg-transparent px-0 py-0 text-ink'
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap break-words text-[15px] leading-7">
            {message.content}
          </p>
        ) : (
          <div className="prose prose-sm max-w-none break-words font-serif text-sm leading-7
            prose-headings:font-sans prose-headings:font-semibold prose-headings:text-ink
            prose-strong:text-ink
            prose-a:text-accent prose-a:underline
            prose-code:rounded prose-code:bg-gray-100
            prose-code:px-1 prose-code:py-0.5
            prose-pre:overflow-x-auto prose-pre:rounded-lg
            prose-pre:bg-gray-900 prose-pre:p-3
            prose-pre:text-white
            prose-table:block prose-table:overflow-x-auto
            prose-th:border prose-th:border-line
            prose-th:bg-gray-50 prose-th:p-2
            prose-td:border prose-td:border-line
            prose-td:p-2
            prose-li:my-0.5">

            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}
      </div>

      {isUser && (
        <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-canvas">
          <User className="h-4 w-4 text-muted" />
        </div>
      )}
    </div>
  )
}

function getActivitySummary(event) {
  if (event.detail) return event.detail

  if (event.type === 'tool_started') return 'Executing...'

  return 'Action completed.'
}

export default function Chat({
  conversationId,
  theme,
  onToggleTheme,
  soundEnabled,
  onToggleSound,
  onRefreshTasks,
  onRefreshConversations
}) {
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [files, setFiles] = useState([])
  const [streamingResponse, setStreamingResponse] = useState('')
  const [activities, setActivities] = useState([])
  const [busy, setBusy] = useState(false)
  const [stopping, setStopping] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [waitingForInput, setWaitingForInput] = useState(false)
  const [mcpApproval, setMcpApproval] = useState(null)
  const [approvalValues, setApprovalValues] = useState({})
  const [approvalSubmitting, setApprovalSubmitting] = useState(false)

  const bottomRef = useRef(null)
  const textareaRef = useRef(null)
  const fileInputRef = useRef(null)
  const pollingRef = useRef(false)
  const soundEnabledRef = useRef(soundEnabled)

  useEffect(() => {
    soundEnabledRef.current = soundEnabled
  }, [soundEnabled])

  // --------------------------------------------------
  // LOAD CONVERSATION AND SAVED ACTIVITY
  // --------------------------------------------------

  const loadConversation = useCallback(async () => {
    try {
      const data = await getConversation(conversationId)

      setMessages(getVisibleMessages(data))

      const status =
        data.status ||
        data.conversation?.status

      setWaitingForInput(status === 'waiting_for_user')
      const pendingApproval = data.pendingApprovals?.[0] || null
      setMcpApproval((current) => (
        current?.id === pendingApproval?.id ? current : pendingApproval
      ))

      const persistedActivities = getPersistedActivities(data)

      setActivities((previous) => {
        // Keep currently running live activities while the backend
        // has not yet saved their results.
        const runningActivities = previous.filter(
          (item) => item.activityStatus === 'running'
        )

        return [
          ...persistedActivities,
          ...runningActivities.filter(
            (running) =>
              !persistedActivities.some(
                (saved) => saved.tool === running.tool
              )
          )
        ]
      })

      setBusy(Boolean(data.isRunning))
      return data
    } catch (err) {
      setError(err.message || 'Could not load this conversation.')
      return null
    } finally {
      setLoading(false)
    }
  }, [conversationId])

  useEffect(() => {
    setMessages([])
    setStreamingResponse('')
    setFiles([])
    if (fileInputRef.current) fileInputRef.current.value = ''
    setActivities([])
    setError('')
    setLoading(true)
    setBusy(false)
    setStopping(false)
    setWaitingForInput(false)
    setMcpApproval(null)
    setApprovalValues({})
    setApprovalSubmitting(false)

    loadConversation()
  }, [loadConversation])

  useEffect(() => {
    if (!mcpApproval) {
      setApprovalValues({})
      return
    }

    const properties = mcpApproval.schema?.properties || {}
    setApprovalValues(Object.fromEntries(
      Object.entries(properties).map(([name, field]) => [
        name,
        field.default ?? (field.type === 'boolean' ? false : '')
      ])
    ))
  }, [mcpApproval])

  // --------------------------------------------------
  // POLL ACTIVE TASK AFTER REFRESH
  // --------------------------------------------------

  useEffect(() => {
    if (!busy) return

    const interval = setInterval(async () => {
      if (pollingRef.current) return

      pollingRef.current = true

      try {
        await loadConversation()
      } finally {
        pollingRef.current = false
      }
    }, 2000)

    return () => clearInterval(interval)
  }, [busy, loadConversation])

  // --------------------------------------------------
  // AUTO SCROLL
  // --------------------------------------------------

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'end'
    })
  }, [messages, streamingResponse, activities, busy])

  // --------------------------------------------------
  // LIVE TOOL ACTIVITY
  // --------------------------------------------------

  const handleProgress = (event) => {
    if (event.type === 'assistant_delta') {
      if (typeof event.content === 'string') {
        setStreamingResponse((previous) => previous + event.content)
        if (event.content && soundEnabledRef.current) {
          playStreamTick()
        }
      }
      return
    }

    if (event.type === 'mcp_approval_required') {
      setMcpApproval(event.approval)
      return
    }

    if (event.type === 'waiting_for_input') {
      setWaitingForInput(true)
      return
    }

    if (
      event.type === 'thinking' ||
      event.type === 'started' ||
      event.type === 'completed' ||
      event.type === 'stopped'
    ) {
      return
    }

    setActivities((previous) => {
      const updated = [...previous]

      if (event.type === 'tool_started') {
        updated.push({
          ...event,
          title: event.tool || 'Running action',
          detail: 'Executing...',
          activityStatus: 'running'
        })

        return updated
      }

      if (event.type === 'tool_completed') {
        const index = updated.findLastIndex(
          (item) =>
            item.tool === event.tool &&
            item.activityStatus === 'running'
        )

        const completed = {
          ...event,
          title: event.tool || 'Action completed',
          detail: getActivitySummary(event),
          activityStatus: 'completed'
        }

        if (index !== -1) {
          updated[index] = completed
        } else {
          updated.push(completed)
        }

        return updated
      }

      if (event.type === 'tool_failed' || event.type === 'failed') {
        const index = updated.findLastIndex(
          (item) =>
            item.tool === event.tool &&
            item.activityStatus === 'running'
        )

        const failed = {
          ...event,
          title: event.tool || 'Action failed',
          detail: event.detail || event.error || 'The action failed.',
          activityStatus: 'failed'
        }

        if (index !== -1) {
          updated[index] = failed
        } else {
          updated.push(failed)
        }
      }

      return updated
    })
  }

  const handleMcpApproval = async (action) => {
    if (!mcpApproval || approvalSubmitting) return

    setApprovalSubmitting(true)
    setError('')

    try {
      const properties = mcpApproval.schema?.properties || {}
      const content = Object.fromEntries(
        Object.entries(approvalValues).filter(([name, value]) => (
          properties[name]?.type === 'boolean' || value !== '' && value !== undefined
        ))
      )

      await respondToMcpApproval(
        conversationId,
        mcpApproval.id,
        action,
        action === 'accept' ? content : {}
      )
      setMcpApproval(null)
      setBusy(true)
    } catch (err) {
      setError(err.message || 'Could not submit approval.')
    } finally {
      setApprovalSubmitting(false)
    }
  }

  // --------------------------------------------------
  // SEND MESSAGE
  // --------------------------------------------------

  const submit = async (event) => {
    event?.preventDefault()

    const message = text.trim()
    const attachedFiles = files

    if ((!message && attachedFiles.length === 0) || busy || loading) return

    setText('')
    setFiles([])
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
    if (fileInputRef.current) fileInputRef.current.value = ''
    setError('')
    setStreamingResponse('')
    setBusy(true)
    setStopping(false)
    setWaitingForInput(false)
    setActivities([])

    setMessages((previous) => [
      ...previous,
      {
        id: `temporary-${Date.now()}`,
        role: 'user',
        content: [
          message,
          attachedFiles.length > 0
            ? `Attached files: ${attachedFiles.map((file) => file.name).join(', ')}`
            : ''
        ].filter(Boolean).join('\n\n')
      }
    ])

    try {
      const finalResult = await streamConversationMessage(
        conversationId,
        message,
        attachedFiles,
        handleProgress
      )

      const data = await loadConversation()
      const visibleMessages = getVisibleMessages(data || {})
      const lastUserIndex = visibleMessages.findLastIndex(
        (item) => item.role === 'user'
      )
      const hasAssistantResponse = visibleMessages
        .slice(lastUserIndex + 1)
        .some((item) => item.role === 'assistant')

      if (
        typeof finalResult === 'string' &&
        finalResult.trim() &&
        !hasAssistantResponse
      ) {
        setMessages((previous) => [
          ...previous,
          {
            id: `temporary-response-${Date.now()}`,
            role: 'assistant',
            content: cleanMessage(finalResult)
          }
        ])
      }

      setStreamingResponse('')

      await Promise.all([
        onRefreshTasks?.(),
        onRefreshConversations?.()
      ])

    } catch (err) {
      setError(err.message || 'Could not send your message.')

      setActivities((previous) =>
        previous.map((item) =>
          item.activityStatus === 'running'
            ? { ...item, activityStatus: 'failed' }
            : item
        )
      )

      await loadConversation()
      setStreamingResponse('')
    } finally {
      setBusy(false)
      setStopping(false)
      setStreamingResponse('')
      textareaRef.current?.focus()
    }
  }

  // --------------------------------------------------
  // STOP AGENT
  // --------------------------------------------------

  const handleStop = async () => {
    if (!busy || stopping) return

    setStopping(true)
    setError('')

    try {
      const result = await stopConversation(conversationId)

      if (!result.success) {
        setError(result.message || 'Could not stop the agent.')
        setStopping(false)
      }
    } catch (err) {
      setError(err.message || 'Could not stop the agent.')
      setStopping(false)
    }
  }

  // --------------------------------------------------
  // KEYBOARD
  // --------------------------------------------------

  const handleKeyDown = (event) => {
    const isModifiedShortcut =
      (event.ctrlKey || event.metaKey || event.altKey) &&
      event.key !== 'Backspace' &&
      event.key !== 'Delete'

    if (
      soundEnabledRef.current &&
      !isModifiedShortcut &&
      !NON_TYPING_KEYS.has(event.key) &&
      !/^F\d{1,2}$/.test(event.key)
    ) {
      playKeySound(event.key)
    }

    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit(event)
    }
  }

  const handleTextChange = (event) => {
    setText(event.target.value)
    event.target.style.height = 'auto'
    event.target.style.height = `${Math.min(event.target.scrollHeight, 160)}px`
  }

  const handleFilesSelected = (event) => {
    const selectedFiles = Array.from(event.target.files || [])
    event.target.value = ''

    if (files.length + selectedFiles.length > MAX_ATTACHMENTS) {
      setError(`Attach no more than ${MAX_ATTACHMENTS} files at once.`)
      return
    }

    const oversizedFile = selectedFiles.find((file) => file.size > MAX_FILE_BYTES)
    if (oversizedFile) {
      setError(`${oversizedFile.name} exceeds the 5 MB per-file limit.`)
      return
    }

    setError('')
    setFiles((previous) => [...previous, ...selectedFiles])
  }

  const taskFailed = activities.some(
    (event) => event.activityStatus === 'failed'
  )
  const successfulActionCount = activities.filter(
    (event) => event.activityStatus === 'completed'
  ).length
  const failedActionCount = activities.filter(
    (event) => event.activityStatus === 'failed'
  ).length
  const runningActionCount = activities.filter(
    (event) => event.activityStatus === 'running'
  ).length
  const approvalRequiredFields = mcpApproval?.schema?.required || []
  const approvalCanBeAccepted = approvalRequiredFields.every((name) => (
    approvalValues[name] !== undefined &&
    approvalValues[name] !== null &&
    approvalValues[name] !== ''
  ))

  return (
    <div className="flex h-full min-h-0 w-full flex-col lg:h-auto lg:flex-1">

      <div className="mx-auto mb-2 flex h-10 w-full max-w-[50rem] shrink-0 justify-end gap-2">
        <button
          type="button"
          onClick={onToggleSound}
          aria-label={soundEnabled ? 'Mute typing sounds' : 'Enable typing sounds'}
          title={soundEnabled ? 'Typing sounds on' : 'Typing sounds off'}
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-white text-muted transition-colors hover:bg-canvas hover:text-ink"
        >
          {soundEnabled
            ? <Volume2 className="h-4 w-4" />
            : <VolumeX className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
          title={theme === 'dark' ? 'Light mode' : 'Dark mode'}
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-white text-muted transition-colors hover:bg-canvas hover:text-ink"
        >
          {theme === 'dark'
            ? <Sun className="h-4 w-4" />
            : <Moon className="h-4 w-4" />}
        </button>
      </div>

      <div className="chat-scrollbar min-h-0 flex-1 overflow-y-auto px-0 pb-5 sm:px-1 sm:pb-8">
        <div className="mx-auto min-h-full w-full max-w-[50rem] space-y-6 sm:space-y-8">

        {loading ? (
          <div className="py-12 text-center text-sm text-muted">
            Loading conversation...
          </div>
        ) : messages.length === 0 && !streamingResponse ? (
          <div className="flex min-h-full flex-col items-center justify-center px-4 pb-8 text-center">
            <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-full bg-canvas">
              <Bot className="h-5 w-5 text-accent" />
            </div>

            <h2 className="font-serif text-2xl font-medium text-ink">
              What can I help you with?
            </h2>

            <p className="mt-3 max-w-md text-[15px] leading-7 text-muted">
              Give me a task, ask a question, or tell me what you want to get done.
            </p>

            <div className="mt-6 flex max-w-lg flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => setText(suggestion)}
                  className="rounded-lg border border-line bg-white px-3 py-2 text-xs text-muted transition-colors hover:border-accent hover:text-ink"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
              />
            ))}
            {streamingResponse && (
              <ChatMessage
                key="streaming-assistant-response"
                message={{
                  id: 'streaming-assistant-response',
                  role: 'assistant',
                  content: streamingResponse
                }}
              />
            )}
          </>
        )}

        {activities.length > 0 && (
          <details className="rounded-md border border-line bg-white px-3 py-2">
            <summary className="flex cursor-pointer list-none items-center gap-2 text-xs text-muted">
              {busy ? (
                <LoaderCircle className="h-3.5 w-3.5 animate-spin text-accent" />
              ) : taskFailed ? (
                <XCircle className="h-3.5 w-3.5 text-red-500" />
              ) : (
                <Activity className="h-3.5 w-3.5 text-green-600" />
              )}

              <span>
                {busy ? stopping ? 'Stopping' : 'Working' : 'Activity'}
                {' · '}{activities.length} {activities.length === 1 ? 'action' : 'actions'}
                {' · '}{successfulActionCount} successful
                {failedActionCount > 0 && ` · ${failedActionCount} failed`}
                {runningActionCount > 0 && ` · ${runningActionCount} running`}
              </span>
            </summary>

            <div className="mt-2 divide-y divide-line/60 border-t border-line">
              {activities.map((activity, index) => (
                <ActivityItem
                  key={activity.id || `${activity.tool}-${index}`}
                  event={activity}
                />
              ))}
            </div>

          </details>
        )}

        {mcpApproval && (
          <section className="rounded-lg border border-amber-300 bg-amber-50 p-4" aria-label={`${mcpApproval.server} approval`}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-ink">
                  {mcpApproval.server} approval
                </p>
                <p className="mt-1 text-xs text-muted">
                  Requested action: <span className="font-medium text-ink">{mcpApproval.tool}</span>
                </p>
              </div>
              <span className="shrink-0 rounded bg-white px-2 py-1 text-[11px] font-medium text-muted">
                Review required
              </span>
            </div>

            {mcpApproval.message && (
              <div className="prose prose-sm mt-3 max-w-none break-words rounded border border-amber-200 bg-white p-3
                prose-headings:my-2 prose-p:my-1 prose-ul:my-1 prose-li:my-0.5
                prose-a:text-accent prose-a:underline">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {mcpApproval.message}
                </ReactMarkdown>
              </div>
            )}

            <div className="mt-3 space-y-3">
              {Object.entries(mcpApproval.schema?.properties || {}).map(([name, field]) => {
                const required = mcpApproval.schema?.required?.includes(name)
                const controlClass = 'mt-1 w-full rounded-md border border-line bg-white px-3 py-2 text-sm text-ink dark:bg-[#222220]'

                return (
                  <label key={name} className="block text-sm text-ink">
                    <span className="font-medium">
                      {field.title || name}{required ? ' *' : ''}
                    </span>
                    {field.description && (
                      <span className="mt-0.5 block text-xs text-muted">
                        {field.description}
                      </span>
                    )}

                    {Array.isArray(field.enum) ? (
                      <select
                        required={required}
                        value={approvalValues[name] ?? ''}
                        onChange={(event) => setApprovalValues((values) => ({
                          ...values,
                          [name]: event.target.value
                        }))}
                        className={controlClass}
                      >
                        <option value="" disabled>Select an option</option>
                        {field.enum.map((option, index) => (
                          <option key={option} value={option}>
                            {field.enumNames?.[index] || option}
                          </option>
                        ))}
                      </select>
                    ) : field.type === 'boolean' ? (
                      <input
                        type="checkbox"
                        checked={Boolean(approvalValues[name])}
                        onChange={(event) => setApprovalValues((values) => ({
                          ...values,
                          [name]: event.target.checked
                        }))}
                        className="ml-2 accent-accent"
                      />
                    ) : (
                      <input
                        type={field.type === 'number' || field.type === 'integer' ? 'number' : 'text'}
                        required={required}
                        value={approvalValues[name] ?? ''}
                        onChange={(event) => setApprovalValues((values) => ({
                          ...values,
                          [name]: field.type === 'number' || field.type === 'integer'
                            ? event.target.value === '' ? '' : Number(event.target.value)
                            : event.target.value
                        }))}
                        className={controlClass}
                      />
                    )}
                  </label>
                )
              })}
            </div>

            <div className="mt-4 flex flex-wrap justify-end gap-2">
              <button
                type="button"
                onClick={() => handleMcpApproval('cancel')}
                disabled={approvalSubmitting}
                className="rounded-md border border-line bg-white px-3 py-2 text-sm font-medium text-ink hover:bg-gray-50 disabled:opacity-50 dark:bg-[#30302d]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => handleMcpApproval('decline')}
                disabled={approvalSubmitting}
                className="rounded-md border border-line bg-white px-3 py-2 text-sm font-medium text-ink hover:bg-gray-50 disabled:opacity-50 dark:bg-[#30302d]"
              >
                Decline
              </button>
              <button
                type="button"
                onClick={() => handleMcpApproval('accept')}
                disabled={approvalSubmitting || !approvalCanBeAccepted}
                className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50"
              >
                {approvalSubmitting ? 'Submitting...' : 'Approve and continue'}
              </button>
            </div>
            <p className="mt-2 text-right text-xs text-muted">
              The action will continue only after you approve it.
            </p>
          </section>
        )}

        {busy && activities.length === 0 && (
          <div className="flex items-center gap-2 text-sm text-muted">
            <LoaderCircle className="h-4 w-4 animate-spin" />
            {stopping ? 'Stopping...' : 'Thinking...'}
          </div>
        )}

          <div ref={bottomRef} />
        </div>
      </div>

      {waitingForInput && !busy && (
        <p className="mb-2 shrink-0 text-xs text-accent">
          The agent is waiting for your reply. Continue in this chat.
        </p>
      )}

      {error && (
        <p className="mb-2 shrink-0 text-sm text-red-600">
          {error}
        </p>
      )}

      <form
        onSubmit={submit}
        className="safe-area-bottom mx-auto mt-2 flex w-full max-w-[50rem] shrink-0 flex-col gap-2 rounded-[18px] border border-[#383836] bg-[#30302d] px-3 py-2 shadow-sm transition-colors focus-within:border-[#555550] sm:mt-3"
      >
        {files.length > 0 && (
          <div className="flex max-w-full flex-wrap gap-2" aria-label="Selected attachments">
            {files.map((file, index) => (
              <span
                key={`${file.name}-${file.lastModified}-${index}`}
                className="flex max-w-full items-center gap-1.5 rounded-md border border-[#4a4a46] px-2 py-1 text-xs text-[#e2e1dc]"
              >
                <FileText className="h-3.5 w-3.5 shrink-0 text-[#aaa9a3]" />
                <span className="max-w-48 truncate">{file.name}</span>
                <button
                  type="button"
                  onClick={() => setFiles((previous) => previous.filter((_, fileIndex) => fileIndex !== index))}
                  aria-label={`Remove ${file.name}`}
                  title={`Remove ${file.name}`}
                  className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[#aaa9a3] hover:bg-[#4a4a46] hover:text-white"
                >
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
        )}

        <div className="flex min-w-0 items-end gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept={ATTACHMENT_ACCEPT}
            multiple
            onChange={handleFilesSelected}
            disabled={busy || loading}
            className="sr-only"
            tabIndex={-1}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={busy || loading || files.length >= MAX_ATTACHMENTS}
            aria-label="Attach files"
            title="Attach files"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-[#d0cfca] transition-colors hover:bg-[#3c3c38] hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Paperclip className="h-4 w-4" />
          </button>

          <textarea
            ref={textareaRef}
            value={text}
            onChange={handleTextChange}
            onKeyDown={handleKeyDown}
            placeholder={waitingForInput ? 'Answer the agent to continue...' : 'Message your agent...'}
            rows={1}
            enterKeyHint="send"
            disabled={busy || loading}
            className="max-h-40 min-h-8 min-w-0 flex-1 resize-none overflow-y-auto bg-transparent text-[15px] leading-7 text-white outline-none placeholder:text-[#aaa9a3] disabled:opacity-50"
          />

          <div className="flex shrink-0 items-center gap-2">
            {busy && (
              <button
                type="button"
                onClick={handleStop}
                disabled={stopping}
                aria-label={stopping ? 'Stopping response' : 'Stop response'}
                title={stopping ? 'Stopping' : 'Stop response'}
                className="flex h-9 w-9 items-center justify-center rounded-full border border-[#4a4a46] text-[#d0cfca] transition-colors hover:bg-[#3c3c38] hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                {stopping ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <Square className="h-3.5 w-3.5" />
                )}
              </button>
            )}

            <button
              type="submit"
              disabled={(!text.trim() && files.length === 0) || busy || loading}
              aria-label="Send message"
              title="Send message"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-[#e8e7e2] text-[#252525] transition-opacity hover:opacity-80 disabled:cursor-not-allowed disabled:opacity-30"
            >
              {busy ? (
                <LoaderCircle className="h-4 w-4 animate-spin" />
              ) : (
                <ArrowUp className="h-4 w-4" />
              )}
            </button>
          </div>
        </div>
      </form>

      <p className="mx-auto mt-2 w-full max-w-[50rem] shrink-0 text-center text-[11px] leading-4 text-muted">
        Automation Agent can make mistakes. Please double-check important actions.
      </p>
    </div>
  )
}
