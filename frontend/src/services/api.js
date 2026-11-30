
const API_BASE_URL = "http://127.0.0.1:8000/api";

// Tasks

export async function createTask(instruction) {
  const response = await fetch(`${API_BASE_URL}/tasks`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ instruction }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to submit task.");
  }

  return await response.json();
}

// Stream a task and receive live agent activity

export async function streamTask(instruction, onEvent) {
  const response = await fetch(`${API_BASE_URL}/tasks/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ instruction }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to start task.");
  }

  if (!response.body) {
    throw new Error("Streaming is not supported by this browser.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";
  let finalResult = null;

  while (true) {
    const { value, done } = await reader.read();

    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const rawEvent of events) {
      const dataLine = rawEvent
        .split("\n")
        .find((line) => line.startsWith("data: "));

      if (!dataLine) continue;

      try {
        const event = JSON.parse(dataLine.slice(6));

        if (event.type === "result") {
          finalResult = event.result;
        } else {
          onEvent?.(event);
        }
      } catch (error) {
        console.error("Could not parse agent event:", error);
      }
    }
  }

  if (finalResult === null) {
    throw new Error("The task stream ended without a final result.");
  }

  return finalResult;
}

export async function getTasks() {
  const response = await fetch(`${API_BASE_URL}/tasks`);

  if (!response.ok) {
    throw new Error("Failed to fetch tasks.");
  }

  return await response.json();
}

export async function getScheduledTasks() {
  const response = await fetch(`${API_BASE_URL}/scheduled-tasks`);

  if (!response.ok) {
    throw new Error("Failed to fetch scheduled tasks.");
  }

  return await response.json();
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

// Notes

export async function getNotes() {
  const response = await fetch(`${API_BASE_URL}/notes`);

  if (!response.ok) {
    throw new Error("Failed to fetch notes.");
  }

  return await response.json();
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

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to create note.");
  }

  return await response.json();
}

// Scripts

export async function getScripts() {
  const response = await fetch(`${API_BASE_URL}/scripts`);

  if (!response.ok) {
    throw new Error("Failed to fetch scripts.");
  }

  return await response.json();
}
