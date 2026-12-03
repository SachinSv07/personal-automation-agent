
const API_BASE_URL = (
  import.meta.env.API_BASE_URL || "http://127.0.0.1:8000/api"
).replace(/\/+$/, "");

async function handleResponse(response, fallbackMessage) {
  if (!response.ok) {
    let message = fallbackMessage;

    try {
      const error = await response.json();
      message = error.detail || message;
    } catch {
      // Keep fallback message.
    }

    throw new Error(message);
  }

  return response.json();
}

// --------------------------------------------------
// SHARED SSE READER
// --------------------------------------------------

async function readEventStream(response, onEvent) {
  if (!response.body) {
    throw new Error("Streaming is not supported by this browser.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";
  let finalResult = null;

  function processEvent(rawEvent) {
    const dataLines = rawEvent
      .split(/\r?\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart());

    if (dataLines.length === 0) return;

    try {
      const event = JSON.parse(dataLines.join("\n"));

      if (event.type === "result") {
        finalResult = event.result;
      } else {
        onEvent?.(event);
      }
    } catch (error) {
      console.error("Could not parse agent event:", error);
    }
  }

  while (true) {
    const { value, done } = await reader.read();

    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split(/\r?\n\r?\n/);
    buffer = events.pop() || "";

    events.forEach(processEvent);
  }

  buffer += decoder.decode();

  if (buffer.trim()) {
    processEvent(buffer);
  }

  if (finalResult === null || finalResult === undefined) {
    throw new Error("The agent stream ended without a final result.");
  }

  return finalResult;
}

// --------------------------------------------------
// TASKS
// --------------------------------------------------

export async function createTask(instruction) {
  const response = await fetch(`${API_BASE_URL}/tasks`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ instruction }),
  });

  return handleResponse(response, "Failed to submit task.");
}

export async function streamTask(instruction, onEvent) {
  const response = await fetch(`${API_BASE_URL}/tasks/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ instruction }),
  });

  if (!response.ok) {
    return handleResponse(response, "Failed to start task.");
  }

  return readEventStream(response, onEvent);
}

export async function getTasks() {
  const response = await fetch(`${API_BASE_URL}/tasks`);
  return handleResponse(response, "Failed to fetch tasks.");
}

export async function getScheduledTasks() {
  const response = await fetch(`${API_BASE_URL}/scheduled-tasks`);
  return handleResponse(response, "Failed to fetch scheduled tasks.");
}

export async function getTaskDetails(taskId) {
  const tasks = await getTasks();

  const task = tasks.find(
    (item) => String(item.id) === String(taskId)
  );

  if (!task) {
    throw new Error("Task not found.");
  }

  return task;
}

// --------------------------------------------------
// CONVERSATIONS
// --------------------------------------------------

export async function createConversation(title = "New conversation") {
  const response = await fetch(`${API_BASE_URL}/conversations`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ title }),
  });

  return handleResponse(response, "Failed to create conversation.");
}

export async function getConversations() {
  const response = await fetch(`${API_BASE_URL}/conversations`);
  return handleResponse(response, "Failed to fetch conversations.");
}

export async function getConversation(conversationId) {
  const response = await fetch(
    `${API_BASE_URL}/conversations/${conversationId}`
  );

  return handleResponse(response, "Failed to load conversation.");
}

export async function streamConversationMessage(
  conversationId,
  message,
  files,
  onEvent
) {
  const body = new FormData()
  body.append("message", message)
  files.forEach((file) => body.append("files", file))

  const response = await fetch(
    `${API_BASE_URL}/conversations/${conversationId}/messages/stream`,
    {
      method: "POST",
      body,
    }
  );

  if (!response.ok) {
    return handleResponse(response, "Failed to send message.");
  }

  return readEventStream(response, onEvent);
}

export async function respondToMcpApproval(
  conversationId,
  approvalId,
  action,
  content = {}
) {
  const response = await fetch(
    `${API_BASE_URL}/conversations/${conversationId}/approvals`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        approval_id: approvalId,
        action,
        content,
      }),
    }
  );

  return handleResponse(response, "Could not submit MCP approval.");
}

// Request cancellation of the active agent run.
// This does not abort the browser's SSE connection.

export async function stopConversation(conversationId) {
  const response = await fetch(
    `${API_BASE_URL}/conversations/${conversationId}/stop`,
    {
      method: "POST",
    }
  );

  return handleResponse(response, "Failed to stop the agent.");
}

// --------------------------------------------------
// NOTES
// --------------------------------------------------

export async function getNotes() {
  const response = await fetch(`${API_BASE_URL}/notes`);
  return handleResponse(response, "Failed to fetch notes.");
}

export async function createNote(data) {
  const response = await fetch(`${API_BASE_URL}/notes`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      title: data.title,
      content: data.content,
    }),
  });

  return handleResponse(response, "Failed to create note.");
}

// --------------------------------------------------
// SCRIPTS
// --------------------------------------------------

export async function getScripts() {
  const response = await fetch(`${API_BASE_URL}/scripts`);
  return handleResponse(response, "Failed to fetch scripts.");
}
