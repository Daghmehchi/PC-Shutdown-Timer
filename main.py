import os
import sys
import tkinter as tk
from tkinter import messagebox
import subprocess
import pystray
from PIL import Image, ImageDraw
import webbrowser
import time
import ctypes

def resource_path(filename):
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, filename)

timer_id = None
remaining = 0
tray_icon = None

mutex = ctypes.windll.kernel32.CreateMutexW(
    None, False, "Local\\CDT_SingleInstance"
)

if ctypes.windll.kernel32.GetLastError() == 183:

    hwnd = None

    for _ in range(20):
        hwnd = ctypes.windll.user32.FindWindowW(None, "CDT")
        if hwnd:
            break
        time.sleep(0.1)

    if hwnd:
        ctypes.windll.user32.ShowWindow(hwnd, 9)
        ctypes.windll.user32.ShowWindow(hwnd, 5)
        ctypes.windll.user32.SetForegroundWindow(hwnd)

    sys.exit()

root = tk.Tk()
confirmation_window = None

window_icon = tk.PhotoImage(file=resource_path("icon.png"))
root.iconphoto(True, window_icon)

power_action = tk.StringVar(
    master=root,
    value="shutdown"
)

# انتخاب نوع عملیات
def execute_power_action():

    action = power_action.get()

    if action == "shutdown":
        subprocess.run(["shutdown", "/s", "/t", "0"])

    elif action == "sleep":
        subprocess.run([
            "powershell",
            "-NoProfile",
            "-Command",
            "Add-Type -AssemblyName System.Windows.Forms; "
            "[System.Windows.Forms.Application]::SetSuspendState("
            "'Suspend', $false, $false)"
        ])

    elif action == "restart":
        subprocess.run(["shutdown", "/r", "/t", "0"])



def show_confirmation():
    global confirmation_window

    seconds_left = 10

    win = tk.Toplevel(root)
    confirmation_window = win

    win.title("CDT - Confirmation")
    win.geometry("320x170")
    win.resizable(False, False)
    win.configure(bg="#20242c")
    win.attributes("-topmost", True)
    win.grab_set()

    tk.Label(
        win,
        text="Are you sure?",
        font=("Arial", 16, "bold"),
        bg="#20242c",
        fg="white"
    ).pack(pady=12)

    message = tk.Label(
        win,
        text="Action will start in 10 seconds",
        font=("Arial", 11),
        bg="#20242c",
        fg="#00d68f"
    )
    message.pack(pady=5)

    def cancel_confirmation():
        global confirmation_window

        win.destroy()
        confirmation_window = None
        timer_label.config(text="CANCELLED")

    def confirm_action():
        global confirmation_window

        win.destroy()
        confirmation_window = None
        execute_power_action()

    def update_confirmation():
        nonlocal seconds_left

        if seconds_left <= 0:
            confirm_action()
            return

        message.config(
            text=f"Action will start in {seconds_left} seconds"
        )

        seconds_left -= 1
        win.after(1000, update_confirmation)

    buttons = tk.Frame(win, bg="#20242c")
    buttons.pack(pady=12)

    tk.Button(
        buttons,
        text="NOW",
        width=10,
        bg="#168b59",
        fg="white",
        command=confirm_action
    ).pack(side="left", padx=8)

    tk.Button(
        buttons,
        text="CANCEL",
        width=10,
        bg="#c0392b",
        fg="white",
        command=cancel_confirmation
    ).pack(side="left", padx=8)

    win.protocol("WM_DELETE_WINDOW", cancel_confirmation)

    update_confirmation()

def countdown():
    global remaining, timer_id

    if remaining <= 0:
        timer_id = None
        show_confirmation()
        return
        
    hours, rem = divmod(remaining, 3600)
    minutes, seconds = divmod(rem, 60)

    timer_label.config(
        text=f"{hours:02}:{minutes:02}:{seconds:02}"
    )

    remaining -= 1

    timer_id = root.after(1000, countdown)




# -------------------------
# شروع تایمر
# -------------------------

def start_timer():
    global remaining

    if timer_id is not None:
        return

    try:
        h = int(hour_entry.get() or 0)
        m = int(min_entry.get() or 0)
        s = int(sec_entry.get() or 0)

        if min(h, m, s) < 0 or m > 59 or s > 59:
            raise ValueError

        remaining = h * 3600 + m * 60 + s

        if remaining <= 0:
            messagebox.showwarning(
                "Warning", "Enter a valid time!"
            )
            return

        countdown()

    except ValueError:
        messagebox.showerror("Error", "Invalid time!")


# -------------------------
# لغو تایمر بدون خروج
# -------------------------

def cancel_timer():
    global timer_id, remaining

    if timer_id is not None:
        root.after_cancel(timer_id)
        timer_id = None

    subprocess.run(
        ["shutdown", "/a"],
        capture_output=True
    )

    remaining = 0
    timer_label.config(text="00:00:00")


# -------------------------
# مخفی کردن پنجره
# -------------------------

def hide_window():
    # پنجره مخفی می‌شود ولی برنامه فعال می‌ماند
    root.withdraw()


# -------------------------
# نمایش مجدد پنجره
# -------------------------

def show_window(icon=None, item=None):
    # اجرای عملیات نمایش در حلقه اصلی Tkinter
    root.after(0, restore_window)


def restore_window():
    root.deiconify()
    root.lift()


# -------------------------
# خروج کامل از برنامه
# -------------------------

def exit_app():
    global timer_id, remaining

    # توقف تایمر پایتون
    if timer_id is not None:
        root.after_cancel(timer_id)
        timer_id = None

    # لغو فرمان خاموش شدن ویندوز
    subprocess.run(
        ["shutdown", "/a"],
        capture_output=True
    )

    # توقف آیکون کنار ساعت
    if tray_icon is not None:
        tray_icon.stop()

    # بستن کامل پنجره و برنامه
    root.destroy()


# -------------------------
# گزینه خروج از منوی Tray
# -------------------------

def cancel_and_exit(icon, item):
    # اجرای خروج در حلقه اصلی Tkinter
    root.after(0, exit_app)


# -------------------------
# ساخت تصویر آیکون
# -------------------------

def create_icon():
    # ساخت تصویر 64 در 64 پیکسل
    image = Image.new("RGB", (64, 64), "#20242c")

    # ابزار رسم روی تصویر
    draw = ImageDraw.Draw(image)

    # رسم یک دایره سبز شبیه ساعت
    draw.ellipse(
        (8, 8, 56, 56),
        fill="#00d68f"
    )

    # رسم عقربه‌های ساعت
    draw.line(
        (32, 32, 32, 17),
        fill="white",
        width=4
    )

    draw.line(
        (32, 32, 44, 32),
        fill="white",
        width=4
    )

    return image


# -------------------------
# ساخت System Tray
# -------------------------

def create_tray():
    global tray_icon

    # ساخت منوی راست کلیک آیکون
    menu = pystray.Menu(

        # باز کردن پنجره برنامه
        pystray.MenuItem(
            "Show Window",
            show_window,
            default=True
        ),

        # لغو خاموشی و خروج کامل
        pystray.MenuItem(
            " Exit ",
            cancel_and_exit
        )
    )

    # ایجاد آیکون در کنار ساعت
    tray_icon = pystray.Icon(
        "ShutdownTimer",
        Image.open(resource_path("icon.ico")),
        "PC Shutdown Timer",
        menu
    )

    # اجرای آیکون بدون متوقف کردن حلقه Tkinter
    tray_icon.run_detached()

footer = tk.Frame(root, bg="#20242c")
footer.pack(side="bottom", pady=5)

tk.Label(
    footer,
    text="Developed by Amirreza_M_Daghmehchi",
    font=("Arial", 8),
    bg="#20242c",
    fg="#777777"
).pack()

github_label = tk.Label(
    footer,
    text="GitHub",
    font=("Arial", 8, "underline"),
    bg="#20242c",
    fg="#3498db",
    cursor="hand2"
)
github_label.pack()

github_label.bind(
    "<Button-1>",
    lambda event: webbrowser.open("https://github.com/Daghmehchi")
)
# -------------------------
# ساخت پنجره اصلی
# -------------------------

root.title("")
root.geometry("350x380")
root.resizable(False, False)
root.configure(bg="#20242c")

# عنوان برنامه
tk.Label(
    root,
    text="PC SHUTDOWN TIMER",
    font=("Arial", 16, "bold"),
    bg="#20242c",
    fg="white"
).pack(pady=20)


# قاب انتخاب عملیات
action_frame = tk.Frame(root, bg="#20242c")


# گزینه خاموش کردن
tk.Radiobutton(
    action_frame,
    text="Shutdown",
    variable=power_action,
    value="shutdown",
    bg="#20242c",
    fg="white",
    selectcolor="#168b59",
    activebackground="#20242c",
    activeforeground="white"
).pack(side="left", padx=5)

# گزینه Sleep
tk.Radiobutton(
    action_frame,
    text="Sleep",
    variable=power_action,
    value="sleep",
    bg="#20242c",
    fg="white",
    selectcolor="#168b59",
    activebackground="#20242c",
    activeforeground="white"
).pack(side="left", padx=5)

# گزینه Restart
tk.Radiobutton(
    action_frame,
    text="Restart",
    variable=power_action,
    value="restart",
    bg="#20242c",
    fg="white",
    selectcolor="#168b59",
    activebackground="#20242c",
    activeforeground="white"
).pack(side="left", padx=5)

def limit_time(value):
    return value == "" or (value.isdigit() and len(value) <= 2)


def check_limit(event):
    entry = event.widget
    value = entry.get()

    if value.isdigit() and int(value) > 59:
        entry.delete(0, tk.END)
        entry.insert(0, "59")
        entry.icursor(tk.END)



# قاب ورودی زمان
frame = tk.Frame(root, bg="#20242c")
frame.pack()


# ورودی ساعت، دقیقه و ثانیه
vcmd = (root.register(limit_time), "%P")

hour_entry = tk.Entry(frame, width=5, justify="center")

min_entry = tk.Entry(
    frame, width=5, justify="center",
    validate="key", validatecommand=vcmd
)

sec_entry = tk.Entry(
    frame, width=5, justify="center",
    validate="key", validatecommand=vcmd
)

min_entry.bind("<KeyRelease>", check_limit)
sec_entry.bind("<KeyRelease>", check_limit)

# مقدار اولیه ورودی‌ها
for entry, default in [
    (hour_entry, "00"),
    (min_entry, "00"),
    (sec_entry, "00")
]:
    entry.pack(side="left", padx=8)
    entry.insert(0, default)

# توضیحات ورودی‌ها
tk.Label(
    root,
    text="HOURS | MINUTES | SECONDS",
    font=("Segoe UI", 8),
    bg="#20242c",
    fg="#aaaaaa"
).pack(pady=8)

action_frame.pack(pady=8)

# نمایشگر زمان
timer_label = tk.Label(
    root,
    text="00:00:00",
    font=("Arial", 30, "bold"),
    bg="#20242c",
    fg="#00d68f"
)
timer_label.pack(pady=15)


# دکمه شروع
tk.Button(
    root,
    text="START",
    width=15,
    bg="#168b59",
    fg="white",
    command=start_timer
).pack(pady=5)


# دکمه لغو تایمر
tk.Button(
    root,
    text="CANCEL",
    width=15,
    bg="#c0392b",
    fg="white",
    command=cancel_timer
).pack(pady=5)


# با کلیک روی ضربدر، پنجره مخفی می‌شود
root.protocol("WM_DELETE_WINDOW", hide_window)


# ساخت آیکون کنار ساعت
create_tray()


# اجرای حلقه اصلی برنامه
root.mainloop()
