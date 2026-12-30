"""Einstiegspunkt: Automatic Keyboard Presser."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.window import App, VERSION  # noqa: E402


def main() -> None:
    print(f"Automatic Keyboard Presser v{VERSION}")
    app = App()
    if "--minimized" in sys.argv or app.settings.get("start_minimized"):
        app.after(400, app._minimize_to_tray)
    app.mainloop()


if __name__ == "__main__":
    main()
