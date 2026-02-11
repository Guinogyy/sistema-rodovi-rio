import sys
import os

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # In dev mode, we are in 'src/' usually. 
        # But assets are in '../assets'.
        # Let's assume the script is running from the project root or src.
        # Ideally, we find the absolute path of the current file's parent's parent.
        
        # If running from src/main.py, __file__ is src/main.py.
        # assets are at assets/ (sibling to src).
        # So we need to go up one level from 'src'.
        
        # Current file directory (src)
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # Project root
        base_path = os.path.dirname(current_dir)
        
    return os.path.join(base_path, relative_path)
