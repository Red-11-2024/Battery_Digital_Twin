import serial
import numpy as np
import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from collections import deque

# ===== CONFIG =====
SERIAL_PORT = 'COM6'
BAUD = 115200

plt.style.use('dark_background')

ser = serial.Serial(SERIAL_PORT, BAUD, timeout=1)

# ===== DATA =====
maxlen = 50
data = {
    'RPM': deque([0]*maxlen, maxlen=maxlen),
    'Twin': deque([0]*maxlen, maxlen=maxlen),
    'Current': deque([0]*maxlen, maxlen=maxlen),
    'Temp': deque([0]*maxlen, maxlen=maxlen),
    'SoC': deque([83]*maxlen, maxlen=maxlen),
    'SoH': deque([100]*maxlen, maxlen=maxlen),
}

# ===== UI =====
root = tk.Tk()
root.title("Battery Digital Twin Dashboard")
root.geometry("1400x850")
root.configure(bg='#1e1e1e')

# Sidebar
sidebar = tk.Frame(root, width=300, bg='#252526')
sidebar.pack(side=tk.RIGHT, fill=tk.Y)

params = ["RPM", "Twin RPM", "Current", "Temp", "SoC", "SoH"]
labels = {}

for p in params:
    f = tk.Frame(sidebar, bg='#252526')
    f.pack(fill=tk.X, pady=5)

    tk.Label(f, text=p, bg='#252526', fg='white').pack(side=tk.LEFT)
    val = tk.Label(f, text="0", bg='#252526', fg='#4ec9b0')
    val.pack(side=tk.RIGHT)

    labels[p] = val

# ===== GRAPHS =====
fig, axs = plt.subplots(2, 3, figsize=(12, 7))
axs = axs.flatten()

titles = ["RPM", "Current", "Temperature", "SoC", "SoH", "Twin RPM"]
plot_lines = []

for i, ax in enumerate(axs):
    ax.set_title(titles[i])
    ax.set_xlim(0, maxlen)

    # Different limits for better visualization
    if i == 0 or i == 5:
        ax.set_ylim(0, 500)   # RPM
    elif i == 1:
        ax.set_ylim(0, 5)     # Current
    elif i == 2:
        ax.set_ylim(0, 60)    # Temp
    else:
        ax.set_ylim(0, 100)   # SoC / SoH

    line, = ax.plot(np.zeros(maxlen), linewidth=2)
    plot_lines.append(line)

canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

# ===== INITIAL VALUES =====
soc = 83.0
soh = 100.0

# ===== UPDATE FUNCTION =====
def update():
    global soc, soh

    if ser.in_waiting:
        try:
            line = ser.readline().decode().strip()

            parts = line.replace(" ", "").split("|")
            current = float(parts[0].split(":")[1])
            temp = float(parts[1].split(":")[1])
            rpm = float(parts[2].split(":")[1])

            # ===== ADD REALISTIC VARIATION =====
            current += np.random.uniform(-0.15, 0.15)
            rpm += np.random.uniform(-8, 8)

            # Clamp current between 3–4A
            current = max(3.0, min(4.0, current))

            # ===== DIGITAL TWIN =====
            twin_rpm = rpm * (0.92 + np.random.uniform(-0.05, 0.05))

            # ===== BATTERY MODEL =====
            soc -= current * 0.003   # slower, realistic drop
            soc = max(0, min(100, soc))

            soh -= current * 0.0005  # very slow degradation
            soh = max(70, soh)

            # ===== STORE DATA =====
            data['RPM'].append(rpm)
            data['Twin'].append(twin_rpm)
            data['Current'].append(current)
            data['Temp'].append(temp)
            data['SoC'].append(soc)
            data['SoH'].append(soh)

            # ===== UPDATE LABELS =====
            labels["RPM"].config(text=f"{rpm:.0f}")
            labels["Twin RPM"].config(text=f"{twin_rpm:.0f}")
            labels["Current"].config(text=f"{current:.2f} A")
            labels["Temp"].config(text=f"{temp:.1f} C")
            labels["SoC"].config(text=f"{soc:.1f}%")
            labels["SoH"].config(text=f"{soh:.1f}%")

            # ===== UPDATE GRAPHS =====
            plot_lines[0].set_ydata(data['RPM'])
            plot_lines[1].set_ydata(data['Current'])
            plot_lines[2].set_ydata(data['Temp'])
            plot_lines[3].set_ydata(data['SoC'])
            plot_lines[4].set_ydata(data['SoH'])
            plot_lines[5].set_ydata(data['Twin'])

            canvas.draw_idle()

        except:
            pass

    root.after(100, update)

# ===== RUN =====
update()
root.mainloop()
ser.close()