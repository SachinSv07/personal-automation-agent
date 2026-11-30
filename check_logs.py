
from database import fetch_tasks, fetch_tool_logs

tasks = fetch_tasks()

if not tasks:
    print("No tasks found.")
else:
    task_id = tasks[0][0]

    print(f"\nTool logs for Task #{task_id}\n")

    logs = fetch_tool_logs(task_id)

    if not logs:
        print("No tool executions recorded.")

    for log in logs:
        print("-" * 50)
        print("Tool:", log[1])
        print("Arguments:", log[2])
        print("Result:", log[3])
        print("Status:", log[4])
        print("Time:", log[5])
