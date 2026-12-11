"""Native biNNet desktop preview. Read-only HTTP client; no backend changes."""
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timezone
from urllib.request import urlopen
from urllib.error import HTTPError

API = 'http://127.0.0.1:8000/api'
BG, PANEL, FG, MUTED, GREEN = '#0b1520', '#142535', '#e6edf3', '#99afc2', '#34d399'


def get(path):
    with urlopen(API + path, timeout=3) as response:
        return json.load(response)


def snapshot():
    try:
        return get('/nodes/live'), 'Live monitoring API'
    except HTTPError as exc:
        if exc.code != 404:
            raise
    # Compatibility with the earlier backend checkpoint. Historical API is capped at 100.
    nodes = get('/nodes')
    latest = {}
    for reading in get('/readings'):
        latest.setdefault(reading['node_id'], reading)
    now = datetime.now(timezone.utc)
    result = []
    for node in nodes:
        reading = latest.get(node['node_id'], {})
        seen = node.get('last_seen')
        online = bool(seen and (now - datetime.fromisoformat(seen)).total_seconds() <= 60)
        fill = reading.get('fill_percent')
        battery = reading.get('battery_percent')
        result.append({**node, **{k: reading.get(k) for k in ('fill_percent', 'battery_percent', 'methane_ppm', 'co2_ppm')},
                       'online': online, 'collection_required': online and fill is not None and fill >= 80,
                       'low_battery': online and battery is not None and battery <= 20})
    return result, 'Compatibility mode: latest 100 readings; older readings may be unavailable'


def format_value(value, suffix=''):
    return '—' if value is None else f'{value:.1f}{suffix}'


class Dashboard:
    def __init__(self, root):
        self.root = root
        root.title('biNNet Control Centre')
        root.configure(bg=BG)
        root.overrideredirect(True)
        root.geometry(f'{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0')
        self.results = queue.Queue()
        self.busy = False
        self.nodes = []
        self.connected = False
        self.search = tk.StringVar()
        self.search.trace_add('write', lambda *_: self.render_table())
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=30, borderwidth=0, font=('DejaVu Sans', 10))
        style.configure('Treeview.Heading', background='#20374b', foreground=FG, font=('DejaVu Sans', 10, 'bold'), relief='flat')
        style.map('Treeview', background=[('selected', '#28526b')], foreground=[('selected', '#ffffff')])
        top = tk.Frame(root, bg=BG)
        top.pack(fill='x', padx=28, pady=(20, 12))
        tk.Label(top, text='●  biNNet', bg=BG, fg=GREEN, font=('DejaVu Sans', 24, 'bold')).pack(side='left')
        tk.Label(top, text='CENTRAL CONTROL SYSTEM', bg=BG, fg=MUTED, font=('DejaVu Sans', 10)).pack(side='left', padx=20)
        tk.Button(top, text='Log out', command=self.logout, bg='#263a4c', fg=FG, activebackground='#38536a', activeforeground=FG, relief='flat', padx=18, pady=8).pack(side='right')
        self.status = tk.Label(root, text='Connecting to local API…', bg=BG, fg=MUTED, anchor='w', font=('DejaVu Sans', 10))
        self.status.pack(fill='x', padx=30, pady=(0, 12))
        cards = tk.Frame(root, bg=BG)
        cards.pack(fill='x', padx=22)
        self.metrics = []
        for i, title in enumerate(['REGISTERED', 'ONLINE', 'COLLECTION REQUIRED', 'LOW BATTERY']):
            cards.columnconfigure(i, weight=1, uniform='card')
            card = tk.Frame(cards, bg=PANEL)
            card.grid(row=0, column=i, sticky='nsew', padx=6, pady=4)
            tk.Label(card, text=title, bg=PANEL, fg=MUTED, font=('DejaVu Sans', 9, 'bold')).pack(anchor='w', padx=16, pady=(13, 0))
            label = tk.Label(card, text='—', bg=PANEL, fg=GREEN if i < 2 else '#fbbf24', font=('DejaVu Sans', 27, 'bold'))
            label.pack(anchor='w', padx=16, pady=(0, 12))
            self.metrics.append(label)
        controls = tk.Frame(root, bg=BG)
        controls.pack(fill='x', padx=28, pady=(18, 8))
        tk.Label(controls, text='Network nodes', bg=BG, fg=FG, font=('DejaVu Sans', 17, 'bold')).pack(side='left')
        tk.Entry(controls, textvariable=self.search, bg=PANEL, fg=FG, insertbackground=FG, relief='flat', width=20).pack(side='right', ipady=7)
        tk.Label(controls, text='Search:', bg=BG, fg=MUTED).pack(side='right', padx=8)
        frame = tk.Frame(root, bg=BG)
        frame.pack(fill='both', expand=True, padx=28, pady=(0, 12))
        columns = ('node', 'status', 'fill', 'battery', 'methane', 'co2')
        self.table = ttk.Treeview(frame, columns=columns, show='headings', selectmode='browse')
        for key, title in zip(columns, ('Node ID', 'Status', 'Fill level', 'Battery', 'CH4 (ppm)', 'CO2 (ppm)')):
            self.table.heading(key, text=title)
            self.table.column(key, width=120, minwidth=75, anchor='center')
        self.table.tag_configure('offline', foreground='#fca5a5')
        self.table.tag_configure('warning', foreground='#fbbf24')
        scrollbar = ttk.Scrollbar(frame, orient='vertical', command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.table.pack(side='left', fill='both', expand=True)
        self.table.bind('<Double-1>', self.details)
        tk.Label(root, text='biNNet OS  /  Preview 0.1  •  Read-only  •  Prototype telemetry (simulator until hardware integration)', bg=BG, fg=MUTED, anchor='w', font=('DejaVu Sans', 9)).pack(fill='x', padx=28, pady=(0, 14))
        root.bind('<Escape>', lambda _: self.logout())
        self.refresh()
        root.after(150, self.poll)

    def refresh(self):
        if not self.busy:
            self.busy = True
            def worker():
                try:
                    self.results.put((True, snapshot()))
                except Exception as exc:
                    self.results.put((False, str(exc)))
            threading.Thread(target=worker, daemon=True).start()
        self.root.after(5000, self.refresh)

    def poll(self):
        try:
            ok, result = self.results.get_nowait()
        except queue.Empty:
            pass
        else:
            self.busy = False
            self.connected = ok
            if ok:
                self.nodes, mode = result
                counts = [len(self.nodes), sum(bool(n['online']) for n in self.nodes), sum(bool(n['collection_required']) for n in self.nodes), sum(bool(n['low_battery']) for n in self.nodes)]
                for label, count in zip(self.metrics, counts):
                    label.config(text=str(count))
                self.status.config(text=f'API connected  |  {mode}  |  Updated {datetime.now():%H:%M:%S}', fg=GREEN)
            else:
                self.nodes = []
                for label in self.metrics:
                    label.config(text='—')
                self.status.config(text='API unavailable — start Uvicorn in VS Code. ' + result[:120], fg='#fca5a5')
            self.render_table()
        self.root.after(150, self.poll)

    def render_table(self):
        selected = self.table.selection()
        self.table.delete(*self.table.get_children())
        term = self.search.get().strip().casefold()
        for n in self.nodes:
            key = n['node_id']
            if term not in key.casefold():
                continue
            status = 'Offline' if not n['online'] else 'Online'
            tag = 'offline' if not n['online'] else 'warning' if n['collection_required'] or n['low_battery'] else ''
            self.table.insert('', 'end', iid=key, values=(key, status, format_value(n.get('fill_percent'), '%'), format_value(n.get('battery_percent'), '%'), format_value(n.get('methane_ppm')), format_value(n.get('co2_ppm'))), tags=(tag,) if tag else ())
        if selected and self.table.exists(selected[0]):
            self.table.selection_set(selected[0])

    def details(self, _event):
        selected = self.table.selection()
        if not selected:
            return
        n = next((n for n in self.nodes if n['node_id'] == selected[0]), None)
        if n:
            messagebox.showinfo(n['node_id'], '\n'.join([f"Status: {'Online' if n['online'] else 'Offline'}", f"Last seen: {n.get('last_seen') or 'Unknown'}", f"Latitude: {n.get('latitude')}", f"Longitude: {n.get('longitude')}", f"Fill: {format_value(n.get('fill_percent'), '%')}", f"Battery: {format_value(n.get('battery_percent'), '%')}"]), parent=self.root)

    def logout(self):
        if messagebox.askyesno('biNNet', 'End this graphical session?', parent=self.root):
            self.root.destroy()


if __name__ == '__main__':
    root = tk.Tk()
    Dashboard(root)
    root.mainloop()
