// Mock data only. Replace with API responses via src/services/api.js.

export const mockTasks = [
  {
    id: 'T-1006',
    description: 'Tell me what tasks you completed today',
    createdAt: '2026-11-30T09:05:00',
    status: 'completed',
    response: 'Today you ran 3 tasks: 2 completed and 1 partially completed.',
    logs: [
      { tool: 'query_task_history', args: { since: '2026-11-30' }, result: '3 tasks found', status: 'completed' },
    ],
  },
  {
    id: 'T-1005',
    description: 'Generate three scripts from my saved notes',
    createdAt: '2026-11-30T08:42:00',
    status: 'partial',
    response: 'Two scripts were saved. The third could not be generated because the note "Habit loops" was empty.',
    logs: [
      { tool: 'read_notes', args: { limit: 10 }, result: 'Returned 10 notes', status: 'completed' },
      { tool: 'generate_script', args: { note_id: 3, version: 1 }, result: 'Saved script "Why motivation fades"', status: 'completed' },
      { tool: 'generate_script', args: { note_id: 5, version: 1 }, result: 'Saved script "The 2-minute rule"', status: 'completed' },
      { tool: 'generate_script', args: { note_id: 4, version: 1 }, result: 'Error: note content is empty', status: 'failed' },
    ],
  },
  {
    id: 'T-1004',
    description: 'Create a note about artificial intelligence',
    createdAt: '2026-11-29T18:20:00',
    status: 'completed',
    response: 'Created the note "Artificial intelligence".',
    logs: [
      { tool: 'create_note', args: { title: 'Artificial intelligence' }, result: 'Note created (id 6)', status: 'completed' },
    ],
  },
  {
    id: 'T-1003',
    description: 'Read my saved scripts',
    createdAt: '2026-11-29T11:02:00',
    status: 'completed',
    response: 'You have 4 saved scripts. The most recent is "The 2-minute rule" (v1).',
    logs: [
      { tool: 'read_scripts', args: {}, result: 'Returned 4 scripts', status: 'completed' },
    ],
  },
  {
    id: 'T-1002',
    description: 'Summarise my notes from this week',
    createdAt: '2026-11-27T20:15:00',
    status: 'failed',
    response: 'The task failed before a summary could be written.',
    logs: [
      { tool: 'read_notes', args: { since: '2026-11-24' }, result: 'Error: database is locked', status: 'failed' },
    ],
  },
]

export const mockNotes = [
  {
    id: 1,
    title: 'Why motivation fades',
    content: 'Motivation is a feeling, not a system. People quit when the feeling drops, so the video should show how to build a default action that works on low-energy days.',
    createdAt: '2026-11-22T10:00:00',
  },
  {
    id: 2,
    title: 'Conversations I keep thinking about',
    content: 'A friend said "I know what to do, I just don\'t do it." Worth unpacking the gap between knowing and acting.',
    createdAt: '2026-11-24T21:30:00',
  },
  {
    id: 3,
    title: 'The 2-minute rule',
    content: 'Start with a version of the habit that takes under two minutes. Consistency first, intensity later.',
    createdAt: '2026-11-26T08:15:00',
  },
  {
    id: 4,
    title: 'Habit loops',
    content: 'Cue, craving, response, reward. Add examples from everyday life, not from textbooks.',
    createdAt: '2026-11-28T17:45:00',
  },
]

export const mockScripts = [
  {
    id: 1,
    title: 'Why motivation fades',
    version: 2,
    createdAt: '2026-11-30T08:43:00',
    content: 'You are not lazy. You are relying on motivation.\n\nMotivation shows up when something is new, then it leaves. What stays is whatever you made easy enough to do on a bad day.\n\nSo stop asking "how do I feel like doing this?" and ask "what is the smallest version I can do today?"\n\nDo that for a week and watch what changes.',
  },
  {
    id: 2,
    title: 'The 2-minute rule',
    version: 1,
    createdAt: '2026-11-30T08:44:00',
    content: 'Here is a rule that sounds too small to work.\n\nTake any habit you want and shrink it until it takes two minutes. Read one page. Write one sentence. Put on your shoes.\n\nThe goal is not the result. The goal is to become someone who shows up.',
  },
  {
    id: 3,
    title: 'Knowing vs doing',
    version: 1,
    createdAt: '2026-11-25T19:10:00',
    content: 'Someone told me: "I know exactly what to do. I just don\'t do it."\n\nThat gap has a name, and it is not a knowledge problem. It is a friction problem.\n\nLet\'s talk about removing friction instead of adding more information.',
  },
  {
    id: 4,
    title: 'Small wins',
    version: 3,
    createdAt: '2026-11-21T12:00:00',
    content: 'Big goals feel heavy because nothing tells you that you are moving.\n\nSmall wins fix that. Finish something tiny, then notice it.\n\nProgress you can see is progress you keep.',
  },
]
