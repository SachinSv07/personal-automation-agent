
import asyncio
from datetime import datetime

from .database import (
    fetch_scheduled_tasks,
    update_scheduled_task
)
from .agent import run_agent


CHECK_INTERVAL = 5


def is_task_due(scheduled_at):
    scheduled_time = datetime.fromisoformat(scheduled_at)

    # Treat timezone-naive times as local machine time.
    if scheduled_time.tzinfo is None:
        scheduled_time = scheduled_time.astimezone()

    return scheduled_time <= datetime.now().astimezone()


async def execute_scheduled_task(task_id, instruction):
    outcome = {}

    def progress_callback(event):
        if event.get("type") in ("completed", "failed"):
            outcome["status"] = event.get("status", "Failed")
            outcome["result"] = event.get("detail", "")

    try:
        # Mark it before execution so this scheduler won't pick it up again.
        update_scheduled_task(task_id, "Running")

        result = await asyncio.to_thread(
            run_agent,
            instruction,
            on_progress=progress_callback
        )

        agent_status = outcome.get("status", "Failed")
        final_status = (
            "Failed" if agent_status == "Failed" else "Completed"
        )

        final_result = outcome.get("result") or str(result)

        update_scheduled_task(
            task_id,
            final_status,
            final_result
        )

        print(
            f"Scheduled task {task_id}: {final_status}"
        )

    except Exception as error:
        update_scheduled_task(
            task_id,
            "Failed",
            str(error)
        )

        print(
            f"Scheduled task {task_id} failed: {error}"
        )


async def scheduler_loop():
    print("Background scheduler started.")

    while True:
        try:
            scheduled_tasks = fetch_scheduled_tasks()

            for task in scheduled_tasks:
                task_id = task[0]
                instruction = task[1]
                scheduled_at = task[2]
                status = task[3]

                if status != "Scheduled":
                    continue

                try:
                    due = is_task_due(scheduled_at)
                except (ValueError, TypeError) as error:
                    update_scheduled_task(
                        task_id,
                        "Failed",
                        f"Invalid scheduled date/time: {error}"
                    )
                    continue

                if due:
                    await execute_scheduled_task(
                        task_id,
                        instruction
                    )

        except Exception as error:
            print(f"Scheduler error: {error}")

        await asyncio.sleep(CHECK_INTERVAL)
