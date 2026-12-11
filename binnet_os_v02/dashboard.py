"""biNNet OS 0.2 — read-only native Qt control centre."""
import json, sys, time, math
from datetime import datetime, timezone
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath, QLinearGradient, QFont
from PySide6.QtWidgets import (QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QScrollArea, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QDialog, QSizePolicy)

API = 'http://127.0.0.1:8000/api'
BG='#101015'; PANEL='#19191f'; BORDER='#2c2c35'; FG='#f3f3f6'; MUTED='#a0a0af'; GREEN='#63e2b0'; VIOLET='#a895ff'; AMBER='#f5c66d'; RED='#ff818d'
STYLE='''
QWidget { background: #101015; color: #f3f3f6; font-family: "DejaVu Sans"; font-size: 13px; }
QLabel { background: transparent; }
QFrame#card { background: #19191f; border: 1px solid #2c2c35; border-radius: 17px; }
QFrame#bar { background: #19191f; border: 1px solid #2c2c35; border-radius: 14px; }
QPushButton { background: #25252f; border: 1px solid #383842; border-radius: 9px; padding: 9px 16px; color: #d9d9e2; }
QPushButton:hover { background: #363344; border-color: #8270cb; }
QPushButton:checked { background: #e8e5f7; color: #15131d; border-color: #e8e5f7; font-weight: bold; }
QLineEdit { background: #22222b; border: 1px solid #3a3a47; border-radius: 10px; padding: 9px 12px; selection-background-color: #6855b8; }
QTableWidget { background: #19191f; alternate-background-color: #1d1d25; border: 0; gridline-color: #272730; selection-background-color: #40365f; }
QTableWidget::item { padding: 8px; border-bottom: 1px solid #282830; }
QHeaderView::section { background: #24242e; color: #a9a9b7; padding: 10px 5px; border: 0; font-weight: bold; }
QScrollArea { border: 0; background: transparent; } QScrollArea > QWidget > QWidget { background: #101015; }
QScrollBar:vertical { background: #18181e; width: 9px; border: 0; } QScrollBar::handle:vertical { background: #41414e; border-radius: 4px; min-height: 30px; } QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: #18181e; height: 9px; } QScrollBar::handle:horizontal { background: #41414e; border-radius: 4px; min-width: 30px; } QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal { width: 0; }
QToolTip { background: #292936; color: white; border: 1px solid #484858; }
'''
def get(path):
    with urlopen(API+path, timeout=3) as r: return json.load(r)
def fetch():
    nodes=get('/nodes/live')
    if not isinstance(nodes,list): raise ValueError('Unexpected live API response')
    try: health=get('/health')
    except Exception: health={}
    return nodes,health

def metrics(nodes):
    live=[n for n in nodes if n.get('online')]
    fills=[n['fill_percent'] for n in live if n.get('fill_percent') is not None]
    alerts=[(n,a) for n in nodes for a in (n.get('alerts') or [])]
    return dict(total=len(nodes), online=len(live), collect=sum(bool(n.get('collection_required')) for n in nodes), battery=sum(bool(n.get('low_battery')) for n in nodes), fill=sum(fills)/len(fills) if fills else None, availability=100*len(live)/len(nodes) if nodes else None, alerts=alerts)

def label(s='',size=13,color=FG,bold=False):
    w=QLabel(s); w.setStyleSheet(f'font-size:{size}px;color:{color};font-weight:{700 if bold else 400};background:transparent;border:0;'); return w

def box(parent=None):
    f=QFrame(parent); f.setObjectName('card'); l=QVBoxLayout(f); l.setContentsMargins(18,15,18,15); l.setSpacing(9); return f,l

def fmt(v,suffix=''):
    return '—' if v is None else f'{v:.1f}{suffix}'

class Plot(QWidget):
    def __init__(self,kind='line'):
        super().__init__(); self.kind=kind; self.values=[]; self.value=None; self.setMinimumHeight(155); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); w=self.width(); h=self.height()
        if self.kind=='gauge':
            cx=w/2; cy=h*.70; r=min(w*.35,h*.58); seg=24
            for i in range(seg):
                a=math.radians(200-220*i/(seg-1)); a2=math.radians(200-220*(i+.65)/(seg-1))
                active=self.value is not None and (i+.5)/seg<=self.value/100
                p.setPen(QPen(QColor(VIOLET if active else '#363640'),max(6,r*.14),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(cx+r*math.cos(a),cy-r*math.sin(a)),QPointF(cx+r*math.cos(a2),cy-r*math.sin(a2)))
            p.setPen(QColor(FG)); p.setFont(QFont('DejaVu Sans',24,QFont.Weight.Bold)); p.drawText(QRectF(0,cy-42,w,48),Qt.AlignmentFlag.AlignCenter,fmt(self.value,'%'))
            p.setPen(QColor(MUTED)); p.setFont(QFont('DejaVu Sans',9)); p.drawText(QRectF(0,cy+7,w,24),Qt.AlignmentFlag.AlignCenter,'Nodes communicating'); return
        left=37; right=w-9; top=12; bottom=h-30
        p.setFont(QFont('DejaVu Sans',8));
        for v in (0,25,50,75,100):
            y=bottom-(bottom-top)*v/100; p.setPen(QPen(QColor('#32323c'),1,Qt.PenStyle.DashLine)); p.drawLine(QPointF(left,y),QPointF(right,y)); p.setPen(QColor(MUTED)); p.drawText(QRectF(0,y-9,left-5,18),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,f'{v}%')
        if not self.values:
            p.setPen(QColor(MUTED)); p.drawText(QRectF(left,top,right-left,bottom-top),Qt.AlignmentFlag.AlignCenter,'Waiting for online readings'); return
        points=[QPointF(left+(right-left)*i/max(1,len(self.values)-1),bottom-(bottom-top)*max(0,min(100,v))/100) for i,v in enumerate(self.values)]
        path=QPainterPath(points[0]);
        for pt in points[1:]: path.lineTo(pt)
        if len(points)>1:
            area=QPainterPath(path); area.lineTo(points[-1].x(),bottom); area.lineTo(points[0].x(),bottom); area.closeSubpath(); g=QLinearGradient(0,top,0,bottom); g.setColorAt(0,QColor(168,149,255,100)); g.setColorAt(1,QColor(168,149,255,0)); p.fillPath(area,g)
        p.setPen(QPen(QColor('#7866c0'),7,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(path); p.setPen(QPen(QColor('#c9bdff'),2.4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(path); p.setBrush(QColor('#ded5ff')); p.drawEllipse(points[-1],3,3)
        p.setPen(QColor(MUTED)); p.drawText(QRectF(left,bottom+7,right-left,20),Qt.AlignmentFlag.AlignLeft,'Session samples'); p.drawText(QRectF(left,bottom+7,right-left,20),Qt.AlignmentFlag.AlignRight,'Latest')

class Dashboard(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('biNNet OS'); self.setWindowFlags(Qt.WindowType.Window|Qt.WindowType.FramelessWindowHint); self.nodes=[]; self.health={}; self.samples=deque(maxlen=120); self.pool=ThreadPoolExecutor(max_workers=1); self.future=None; self.last=None; self.connected=False
        root=QVBoxLayout(self); root.setContentsMargins(22,18,22,12); root.setSpacing(13)
        bar=QFrame(); bar.setObjectName('bar'); b=QHBoxLayout(bar); b.setContentsMargins(16,8,12,8); b.setSpacing(7); b.addWidget(label('◉  biNNet',23,GREEN,True)); b.addStretch(); self.nav=[]; self.stack=QStackedWidget()
        for i,name in enumerate(['Overview','Nodes','Alerts','Analytics','System']):
            btn=QPushButton(name); btn.setCheckable(True); btn.clicked.connect(lambda checked=False,index=i:self.switch(index)); self.nav.append(btn); b.addWidget(btn)
        b.addStretch(); self.clock=label('',12,MUTED); b.addWidget(self.clock); logout=QPushButton('Log out'); logout.clicked.connect(self.confirm_logout); b.addWidget(logout); root.addWidget(bar)
        self.pages=[]
        for _ in range(5):
            scroll=QScrollArea(); scroll.setWidgetResizable(True); page=QWidget(); lay=QVBoxLayout(page); lay.setContentsMargins(2,2,8,2); lay.setSpacing(12); scroll.setWidget(page); self.stack.addWidget(scroll); self.pages.append(lay)
        root.addWidget(self.stack,1)
        foot=QHBoxLayout(); self.status=label('Connecting to local monitoring API…',12,MUTED); foot.addWidget(self.status,1); foot.addWidget(label('biNNet OS  /  v0.2  •  Prototype',12,MUTED)); root.addLayout(foot)
        self.build_overview(); self.build_nodes(); self.build_alerts(); self.build_analytics(); self.build_system(); self.switch(0)
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(250); self.tick()
    def heading(self,l,title,sub):
        l.addWidget(label(title,26,FG,True)); l.addWidget(label(sub,12,MUTED))
    def switch(self,i):
        self.stack.setCurrentIndex(i)
        for j,b in enumerate(self.nav): b.setChecked(j==i)
    def build_overview(self):
        l=self.pages[0]; self.heading(l,'Network overview','Central control centre  /  Latest sensor measurements')
        g=QGridLayout(); g.setSpacing(12); self.kpis={}
        for i,(key,title,desc,col) in enumerate([('total','Registered nodes','Network inventory',FG),('online','Online nodes','Received within 60 s',GREEN),('collect','Collection required','Fill level ≥ 80%',AMBER),('battery','Low battery','Battery ≤ 20%',AMBER)]):
            c,v=box(); v.addWidget(label(title,13,MUTED,True)); num=label('—',34,col,True); v.addWidget(num); v.addWidget(label(desc,11,MUTED)); self.kpis[key]=num; g.addWidget(c,0,i); g.setColumnStretch(i,1)
        l.addLayout(g); middle=QHBoxLayout(); middle.setSpacing(12)
        c,v=box(); v.addWidget(label('Average fill trend',16,FG,True)); v.addWidget(label('Online nodes • samples captured during this session',11,MUTED)); self.plot=Plot(); v.addWidget(self.plot,1); c.setMinimumHeight(230); middle.addWidget(c,2)
        c,v=box(); v.addWidget(label('Network availability',16,FG,True)); v.addWidget(label('Current online / registered ratio',11,MUTED)); self.gauge=Plot('gauge'); v.addWidget(self.gauge,1); middle.addWidget(c,1); l.addLayout(middle)
        bottom=QHBoxLayout(); bottom.setSpacing(12); c,v=box(); v.addWidget(label('Priority queue',16,FG,True)); self.priority=label('Waiting for data',13,MUTED); self.priority.setWordWrap(True); v.addWidget(self.priority); v.addStretch(); b=QPushButton('View all nodes'); b.clicked.connect(lambda:self.switch(1)); v.addWidget(b); bottom.addWidget(c,1)
        c,v=box(); v.addWidget(label('Active alerts',16,FG,True)); self.summary=label('Waiting for data',13,MUTED); self.summary.setWordWrap(True); v.addWidget(self.summary); v.addStretch(); b=QPushButton('Open alert centre'); b.clicked.connect(lambda:self.switch(2)); v.addWidget(b); bottom.addWidget(c,1); l.addLayout(bottom); l.addStretch()
    def build_nodes(self):
        l=self.pages[1]; self.heading(l,'Network nodes','Search, inspect and monitor every registered bin'); c,v=box(); self.search=QLineEdit(); self.search.setPlaceholderText('Search by node ID or status…'); self.search.textChanged.connect(self.render_table); v.addWidget(self.search); self.table=QTableWidget(0,6); self.table.setHorizontalHeaderLabels(['Node','Status','Fill level','Battery','CH₄ (ppm)','CO₂ (ppm)']); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.verticalHeader().hide(); self.table.verticalHeader().setDefaultSectionSize(40); self.table.setAlternatingRowColors(True); self.table.setShowGrid(False); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.cellDoubleClicked.connect(self.inspect); self.table.setMinimumHeight(320); v.addWidget(self.table,1); v.addWidget(label('Double-click any row for node details. Offline readings are last-known values.',11,MUTED)); l.addWidget(c,1)
    def build_alerts(self):
        l=self.pages[2]; self.heading(l,'Alert centre','Current collection, battery and communication warnings'); c,v=box(); self.alert_table=QTableWidget(0,4); self.alert_table.setHorizontalHeaderLabels(['Node','Severity','Type','Message']); h=self.alert_table.horizontalHeader(); h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents); h.setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch); self.alert_table.verticalHeader().hide(); self.alert_table.verticalHeader().setDefaultSectionSize(38); self.alert_table.setShowGrid(False); self.alert_table.setAlternatingRowColors(True); self.alert_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.alert_table.setMinimumHeight(320); v.addWidget(self.alert_table); l.addWidget(c,1)
    def build_analytics(self):
        l=self.pages[3]; self.heading(l,'Network analytics','Session trends and current fill distribution'); c,v=box(); v.addWidget(label('Average fill level over this session',16,FG,True)); self.plot2=Plot(); self.plot2.setMinimumHeight(240); v.addWidget(self.plot2); l.addWidget(c); c,v=box(); v.addWidget(label('Online node fill distribution',16,FG,True)); self.dist=[]
        for title in ['0–24%','25–49%','50–79%','80–94%','95–100%']:
            row=QHBoxLayout(); row.addWidget(label(title,13,MUTED)); bar=QFrame(); bar.setFixedHeight(12); bar.setStyleSheet('background:#32323c;border-radius:6px;'); fill=QFrame(bar); fill.setStyleSheet('background:#a895ff;border-radius:6px;'); fill.setGeometry(0,0,0,12); row.addWidget(bar,1); num=label('—',13,FG,True); num.setFixedWidth(42); row.addWidget(num); v.addLayout(row); self.dist.append((bar,fill,num))
        l.addWidget(c); l.addStretch()
    def build_system(self):
        l=self.pages[4]; self.heading(l,'System information','Local server diagnostics and application status'); c,v=box(); self.sysinfo=label('Waiting for server health',15,MUTED); self.sysinfo.setWordWrap(True); v.addWidget(self.sysinfo); l.addWidget(c); c,v=box(); v.addWidget(label('Development status',16,FG,True)); v.addWidget(label('Native Qt interface • read-only telemetry client\nRoute planning, persistent alert history and physical LoRa integration are not yet implemented.',13,MUTED)); l.addWidget(c); l.addStretch()
    def tick(self):
        self.clock.setText(datetime.now().strftime('%H:%M:%S'))
        if self.future is not None and self.future.done():
            try:
                self.nodes,self.health=self.future.result(); self.connected=True; self.last=datetime.now(); self.refresh()
            except Exception as e:
                self.connected=False; self.status.setText('API unavailable • last values retained (stale) • '+str(e)[:130]); self.status.setStyleSheet(f'color:{AMBER};background:transparent;');
            self.future=None; self.next_poll=time.monotonic()+5
        if self.future is None and time.monotonic()>=getattr(self,'next_poll',0): self.future=self.pool.submit(fetch)
    def refresh(self):
        m=metrics(self.nodes); self.status.setText(f'●  API connected  •  Updated {self.last:%H:%M:%S}  •  Local monitoring  •  Prototype data'); self.status.setStyleSheet(f'color:{GREEN};background:transparent;');
        for key,w in self.kpis.items(): w.setText(str(m[key]))
        if m['fill'] is not None: self.samples.append(m['fill'])
        for plot in (self.plot,self.plot2): plot.values=list(self.samples); plot.update()
        self.gauge.value=m['availability']; self.gauge.update()
        priority=sorted((n for n in self.nodes if n.get('collection_required')),key=lambda n:n.get('fill_percent') or 0,reverse=True)[:3]
        self.priority.setText('\n'.join(f"{n['node_id']}     •     {fmt(n.get('fill_percent'),'%')} full" for n in priority) or 'No current collection requests')
        a=m['alerts']; crit=sum(x.get('severity')=='critical' for _,x in a); self.summary.setText(f'{len(a)} active alerts   •   {crit} critical\n{m["total"]-m["online"]} offline nodes   •   {m["battery"]} low battery')
        self.render_table(); self.alert_table.setRowCount(len(a));
        for r,(n,x) in enumerate(sorted(a,key=lambda e:e[1].get('severity')!='critical')):
            for j,val in enumerate([n['node_id'],x.get('severity','').upper(),x.get('type','').replace('_',' '),x.get('message','')]):
                item=QTableWidgetItem(str(val));
                if j==1: item.setForeground(QColor(RED if x.get('severity')=='critical' else AMBER))
                self.alert_table.setItem(r,j,item)
        f=[n['fill_percent'] for n in self.nodes if n.get('online') and n.get('fill_percent') is not None]; bounds=[(0,25),(25,50),(50,80),(80,95),(95,101)]
        for (bar,fill,num),(lo,hi) in zip(self.dist,bounds):
            count=sum(lo<=x<hi for x in f); num.setText(str(count)); fill.setGeometry(0,0,round(bar.width()*count/max(1,len(f))),12)
        h=self.health; self.sysinfo.setText(f"Hostname: {h.get('hostname','Unavailable')}\nArchitecture: {h.get('architecture','—')}\nOperating system: {h.get('operating_system','—')}\nBackend uptime: {h.get('uptime_seconds','—')} seconds\nAPI: {API}\nSession average fill: {fmt(m['fill'],'%')}")
    def render_table(self):
        query=self.search.text().lower().strip(); rows=[n for n in self.nodes if query in (str(n.get('node_id',''))+' '+str(n.get('status',''))).lower()]; self.table.setRowCount(len(rows));
        for r,n in enumerate(rows):
            vals=[n.get('node_id',''), 'Online' if n.get('online') else 'Offline',fmt(n.get('fill_percent'),'%'),fmt(n.get('battery_percent'),'%'),fmt(n.get('methane_ppm')),fmt(n.get('co2_ppm'))]
            for j,val in enumerate(vals):
                item=QTableWidgetItem(str(val)); item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if j else Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft)
                if j==1: item.setForeground(QColor(GREEN if n.get('online') else RED))
                if j==2 and n.get('collection_required') or j==3 and n.get('low_battery'): item.setForeground(QColor(AMBER))
                self.table.setItem(r,j,item)
    def inspect(self,row,col):
        item=self.table.item(row,0)
        if not item:return
        n=next((x for x in self.nodes if x.get('node_id')==item.text()),None)
        if not n:return
        d=QDialog(self); d.setWindowTitle('Node details'); d.setWindowFlags(Qt.WindowType.Dialog|Qt.WindowType.FramelessWindowHint); d.resize(480,350); v=QVBoxLayout(d); v.setContentsMargins(22,22,22,22); v.addWidget(label(n['node_id'],25,GREEN,True)); v.addWidget(label('\n'.join(f'{k}: {value}' for k,value in [('Status',n.get('status')),('Fill',fmt(n.get('fill_percent'),'%')),('Battery',fmt(n.get('battery_percent'),'%')),('Methane',fmt(n.get('methane_ppm'),' ppm')),('CO₂',fmt(n.get('co2_ppm'),' ppm')),('Latitude',n.get('latitude')),('Longitude',n.get('longitude')),('Last received',n.get('last_seen'))]),14)); v.addStretch(); b=QPushButton('Close'); b.clicked.connect(d.accept); v.addWidget(b); d.exec()
    def confirm_logout(self):
        d=QDialog(self); d.setWindowFlags(Qt.WindowType.Dialog|Qt.WindowType.FramelessWindowHint); d.resize(370,160); v=QVBoxLayout(d); v.setContentsMargins(20,20,20,20); v.addWidget(label('End administrator session?',18,FG,True)); v.addWidget(label('Backend services are not stopped by logout.',12,MUTED)); row=QHBoxLayout(); cancel=QPushButton('Cancel'); cancel.clicked.connect(d.reject); yes=QPushButton('Log out'); yes.clicked.connect(d.accept); row.addWidget(cancel); row.addWidget(yes); v.addLayout(row)
        if d.exec()==QDialog.DialogCode.Accepted: self.close()
    def closeEvent(self,event):
        self.timer.stop(); self.pool.shutdown(wait=False,cancel_futures=True); event.accept()

if __name__=='__main__':
    app=QApplication(sys.argv); app.setStyle('Fusion'); app.setStyleSheet(STYLE); w=Dashboard(); w.setGeometry(app.primaryScreen().geometry()); w.showFullScreen(); sys.exit(app.exec())
