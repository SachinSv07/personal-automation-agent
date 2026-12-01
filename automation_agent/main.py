
from .database import initialize_database, recover_incomplete_tasks
from .agent import run_agent


def main():

    initialize_database()

    recovered = recover_incomplete_tasks()

    if recovered:
        print(
            f"\nFound {recovered} interrupted task(s). "
            "They have been marked as Failed."
        )

    print("\nPersonal Automation Agent")
    print("Type 'exit' to quit.\n")

    try:
        while True:

            user_input = input("You: ").strip()

            if user_input.lower() == "exit":
                print("\nAgent stopped.")
                break

            if not user_input:
                continue

            response = run_agent(user_input)

            print(f"\nAgent: {response}\n")

    except KeyboardInterrupt:
        print("\n\nAgent stopped by user.")


if __name__ == "__main__":
    main()
