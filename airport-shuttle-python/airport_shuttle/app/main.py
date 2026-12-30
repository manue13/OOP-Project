"""Start of the complete program.

Author: Student 2
"""

from airport_shuttle.app.console_app import ConsoleApp


def main() -> None:
    try:
        ConsoleApp().start()
    except (EOFError, KeyboardInterrupt):
        print()
    print("Goodbye.")


if __name__ == "__main__":
    main()
