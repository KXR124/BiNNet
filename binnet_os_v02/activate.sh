#!/bin/sh
set -eu
cd "$HOME/binnet/binnet_os_v02"
/usr/bin/python3 -c 'from PySide6.QtWidgets import QApplication; from PySide6.QtGui import QPainter; print("Qt ready")'
/usr/bin/python3 -m py_compile dashboard.py
mkdir -p "$HOME/binnet/logs"
if [ ! -f "$HOME/.xsession.before-qt" ]; then
    cp "$HOME/.xsession" "$HOME/.xsession.before-qt"
fi
cat > "$HOME/.xsession" <<'EOF'
#!/bin/sh
cd "$HOME/binnet"
export QT_QPA_PLATFORM=xcb
exec /usr/bin/python3 "$HOME/binnet/binnet_os_v02/dashboard.py" >> "$HOME/binnet/logs/desktop-qt.log" 2>&1
EOF
chmod +x "$HOME/.xsession"
printf '%s\n' 'Qt session configured. Log out of the old graphical session, then reconnect.'
