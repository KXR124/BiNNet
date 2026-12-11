biNNet OS — modern native preview v0.2
=====================================
This preview replaces only the graphical session application. It does not
modify the XRDP login, FastAPI backend, simulator or SQLite database.
Requires Debian 13 ARM64, python3-pyside6.qtwidgets, existing XRDP Xorg
session, and the monitoring API at http://127.0.0.1:8000/api/nodes/live.
Install system Qt bindings using apt, not the project virtualenv.

Extract into ~/binnet, then run:
  sudo apt install -y python3-pyside6.qtwidgets
  curl http://127.0.0.1:8000/api/nodes/live
  cd ~/binnet/binnet_os_v02
  sh activate.sh
Log out of the old graphical session, then reconnect with Windows RDP via
your existing SSH tunnel. Keep Uvicorn and the simulator running for live data.

Rollback (via SSH):
  cp ~/.xsession.before-qt ~/.xsession
Then end the graphical session and reconnect. If the new session crashes,
look at ~/binnet/logs/desktop-qt.log. No XRDP service restart is required.

The UI is read-only. The trend is based on samples collected during this
application session, not stored history. Simulator data remains synthetic.
No route planning, account management, physical control or permanent alert
history is implemented. XRDP's existing real Linux login stays in place.
