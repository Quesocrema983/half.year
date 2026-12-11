"""HALF.YEAR — el regalo de 6 meses.

Punto de entrada: python main.py
"""
import os
import sys
import traceback


def _log_crash():
    try:
        base = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
                else os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, "HALF.YEAR_error.log")
        with open(path, "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        from src.app import App
        App().run()
    except Exception:
        _log_crash()
        raise
