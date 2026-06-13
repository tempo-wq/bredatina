import os
import sys

# Add the src/obsidian_myvers folder to sys.path so internal imports work
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "obsidian_myvers"))

from main import main

if __name__ == "__main__":
    main()
