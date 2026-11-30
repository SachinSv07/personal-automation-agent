
from database import initialize_database, create_task, update_task, fetch_tasks

initialize_database()

task_id = create_task("Test task execution history")

update_task(
    task_id,
    "Completed",
    "Task history is working successfully."
)

tasks = fetch_tasks()

for task in tasks:
    print("-" * 40)
    print("ID:", task[0])
    print("Instruction:", task[1])
    print("Status:", task[2])
    print("Result:", task[3])
    print("Created:", task[4])
    print("Completed:", task[5])
