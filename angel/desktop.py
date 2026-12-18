"""Small Windows control window, independent of developer tools."""

import ctypes
import os
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox

from .adapters import Enrollment, local_binding, local_id
from .enrollment import Refusal
from .offline import runtime


def confirm_lab():
    """One local administrator opt-in, persisted under the protected machine hive."""
    import winreg
    import sys

    if not ctypes.windll.shell32.IsUserAnAdmin():
        raise Refusal("identity.admin")
    version = sys.getwindowsversion()
    if version.product_type not in (2, 3) or version.build != 26100:
        raise Refusal("identity.product")
    computer = os.environ["COMPUTERNAME"]
    uid = local_id()
    enrollment = Enrollment(uuid=uid, computer=computer, authorized=True)
    binding = local_binding(uid, computer)
    path = r"SOFTWARE\AngelAI"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            if winreg.QueryValueEx(key, "Enrollment")[0] == binding:
                return enrollment
    except FileNotFoundError:
        pass
    if (
        ctypes.windll.user32.MessageBoxW(
            None,
            f"Enroll this Windows Server 2025 computer ({computer}) for local administration?\n\n"
            "AngelAI will read server state using your Windows administrator session. "
            "Every change requires a reviewed plan. No remote listener will be opened.\n\n"
            "A current backup is recommended before infrastructure changes.",
            "AngelAI | Authorize this server",
            0x124,
        )
        != 6
    ):
        raise SystemExit(0)
    with winreg.CreateKeyEx(
        winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE
    ) as key:
        winreg.SetValueEx(key, "Enrollment", 0, winreg.REG_SZ, binding)
    return enrollment


def start_inventory(enrollment):
    """Show elapsed time during first Server Manager initialization."""
    from concurrent.futures import ThreadPoolExecutor
    from time import monotonic
    from .adapters import Guest

    root = tk.Tk()
    root.title("AngelAI | Windows Server 2025")
    root.resizable(False, False)
    root.protocol("WM_DELETE_WINDOW", lambda: None)
    status = tk.Label(
        root,
        text="Reading Windows Server inventory…",
        padx=26,
        pady=18,
        font=("Segoe UI", 11),
        bg="#12121e",
        fg="#c2abff",
    )
    status.pack()
    start = monotonic()
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(Guest, enrollment)

            def progress():
                if task.done():
                    root.quit()
                    return
                status.configure(
                    text=f"Reading Windows Server inventory · {int(monotonic() - start)} s\nServer Manager may take several minutes."
                )
                root.after(500, progress)

            root.after(10, progress)
            root.mainloop()
            return task.result()
    finally:
        root.destroy()


def control(server, sock, url, engine):
    worker = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    worker.start()
    root = tk.Tk()
    root.title("AngelAI · 1.0.0")
    root.resizable(False, False)
    bg = "#12121e"
    root.configure(background=bg, padx=32, pady=24)

    def label(text, size, fg):
        tk.Label(
            root, text=text, bg=bg, fg=fg, font=("Segoe UI", size), justify="left"
        ).pack(anchor="w", pady=3)

    label("AngelAI", 24, "#c2abff")
    label(
        "Simulation only"
        if engine.adapter.simulated
        else "Authorized server · " + engine.adapter.target,
        13,
        "#ffca82",
    )
    label(
        "Qwen 2.5 · Local CPU"
        if runtime.installed
        else "Local rules · Model files unavailable",
        11,
        "#b3b3c9",
    )
    if not engine.adapter.simulated:
        f = engine.adapter.initial
        label(
            "At launch · "
            + (", ".join(f.get("staticIPv4", [])) or "No static IPv4")
            + " · "
            + str(f.get("adaptersUp", 0))
            + " active",
            10,
            "#b3b3c9",
        )
        label("Roles · " + (", ".join(f["roles"]) or "None in catalog"), 10, "#b3b3c9")
        label(
            "Domain · "
            + (f["domain"] or "No local DC")
            + (" · Restart pending" if f["restart"] else ""),
            10,
            "#b3b3c9",
        )
    label("Keep this window open during your session.", 10, "#b3b3c9")

    def launch():
        if server.started:
            webbrowser.open(url)
        elif worker.is_alive():
            root.after(200, launch)
        else:
            messagebox.showerror(
                "AngelAI", "Could not start local server.", parent=root
            )

    def close():
        if engine.lock.locked() or runtime.lock.locked():
            messagebox.showinfo(
                "AngelAI",
                "A task is running. Wait for completion before exiting.",
                parent=root,
            )
            return
        server.should_exit = True
        worker.join(timeout=6)
        runtime.stop()
        root.destroy()

    for name, cmd, col in [
        ("Open AngelAI", launch, "#7350d0"),
        ("Exit", close, "#292942"),
    ]:
        tk.Button(
            root,
            text=name,
            command=cmd,
            font=("Segoe UI", 11),
            bg=col,
            fg="white",
            relief="flat",
            padx=12,
            pady=7,
        ).pack(fill="x", pady=6)
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(300, launch)
    root.mainloop()
