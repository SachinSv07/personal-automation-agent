
from database import fetch_scripts

scripts = fetch_scripts()

if not scripts:
    print("No scripts found.")
else:
    print(f"\nTotal scripts saved: {len(scripts)}\n")

    for script in scripts:
        script_id, idea, version, content = script

        print("-" * 50)
        print(f"ID: {script_id}")
        print(f"Idea: {idea}")
        print(f"Version: {version}")
        print(f"Content: {content[:150]}...")
