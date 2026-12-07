"""
RUN THIS FILE TO START THE PROJECT.

In VS Code: open this file and click the Play (Run) button at the top right.
It will set everything up and open the project in your browser.
"""
import os
import subprocess
import sys
import threading
import webbrowser

# always work inside the project folder
os.chdir(os.path.dirname(os.path.abspath(__file__)))
PYTHON = sys.executable


def manage(*args):
    subprocess.check_call([PYTHON, "manage.py", *args])


def main():
    # 1. install Django if it is missing
    try:
        import django  # noqa: F401
    except ImportError:
        print("Installing Django (first time only)...")
        subprocess.check_call([PYTHON, "-m", "pip", "install", "Django"])

    # 2. create the database tables
    manage("makemigrations", "bot")
    manage("migrate")

    # 3. load the 3 months of prices for the 5 companies
    manage("load_data")

    # 4. open the browser and start the server
    threading.Timer(3, lambda: webbrowser.open("http://127.0.0.1:8000/")).start()
    print("\nProject running at http://127.0.0.1:8000/  (press Ctrl + C to stop)\n")
    manage("runserver", "--noreload")


if __name__ == "__main__":
    main()
