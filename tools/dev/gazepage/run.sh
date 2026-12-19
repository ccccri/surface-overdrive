cd /w; export DBUS_SYSTEM_BUS_ADDRESS=unix:path=/tmp/sb
dbus-daemon --session --address=$DBUS_SYSTEM_BUS_ADDRESS --fork --nopidfile
mkdir -p /usr/lib64/qt6/plugins/plasma/kcms/systemsettings; cp /k/kcm_gaze.so /usr/lib64/qt6/plugins/plasma/kcms/systemsettings/
Xvfb :5 -screen 0 1240x830x24 >/dev/null 2>&1 & export DISPLAY=:5 LIBGL_ALWAYS_SOFTWARE=1 XDG_CURRENT_DESKTOP=KDE QT_FORCE_STDERR_LOGGING=1
sleep 1; python3 fake.py >fake.log 2>&1 & sleep 1
dbus-run-session kcmshell6 kcm_gaze > kcm.log 2>&1 & sleep 8
W=$(xdotool search --name . | tail -1); for w in $(xdotool search --onlyvisible --name .); do xdotool windowsize $w 1240 830 windowmove $w 0 0; done; sleep 1
import -window root s0.png; [ -n "$1" ] || exit 0
xdotool mousemove $1 $2 click 1; sleep 1.5; import -window root s1.png
xdotool mousemove $3 $4 click 1; sleep 1.2; import -window root a.png; sleep 1.2; import -window root b.png; sleep 1.2; import -window root c.png; sleep 1; import -window root d.png; sleep 2.2; import -window root e.png; grep -v explicitly kcm.log | head

pkill -f fake.py; pkill kcmshell6; pkill Xvfb; exit 0
