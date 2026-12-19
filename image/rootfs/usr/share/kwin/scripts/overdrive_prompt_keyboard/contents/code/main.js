// SPDX-License-Identifier: MIT
// Surface Overdrive: the password prompt (polkit) and the on-screen keyboard in tablet mode.
//
// The prompt takes the focus without a touch on its field, and KWin shows the keyboard only after a touch: with no hardware
// keyboard there was no way to type, short of opening the keyboard from the panel (which sent the prompt behind the window).
// In tablet mode the keyboard now opens with the prompt, unless the on-screen keyboard is switched off (mode 0): forceActivate
// shows it even then (owner, 2026-12-19). The panel's item still opens it by hand.
//
// The prompt also fits its content again. It has a fixed size (minimum = maximum = its content) and updates it when a message
// appears (Gaze's blue line) or is closed, but KWin does not resize a window that is already on screen to new limits: the
// message pushed Details, OK and Cancel out of it (owner, 2026-12-10/11). While a prompt is open its limits are checked a few
// times a second and the window is resized to them, keeping its middle where it was. KWin itself can resize it (tried on the
// tablet: the buttons came back); the prompt's own request is what gets lost.

function isPrompt(w) {
    return !!w && (String(w.resourceClass).indexOf("polkit") >= 0 || String(w.desktopFileName).indexOf("polkit") >= 0);
}

function fit(w) {
    const min = w.minSize, max = w.maxSize;
    if (!min || !max || min.height !== max.height || min.height <= 0)
        return;     // not a fixed size: the prompt changed, leave it to KWin
    const frame = w.frameGeometry, client = w.clientGeometry;
    const diff = min.height - client.height;
    if (Math.abs(diff) < 1)
        return;
    const area = workspace.clientArea(KWin.PlacementArea, w);
    const height = frame.height + diff;
    const y = Math.max(area.y, Math.min(frame.y - diff / 2, area.y + area.height - height));
    w.frameGeometry = {x: frame.x, y: y, width: frame.width, height: height};
}

workspace.windowAdded.connect(w => {
    if (!isPrompt(w))
        return;
    const fitter = new QTimer();
    fitter.interval = 150;
    fitter.timeout.connect(() => fit(w));
    fitter.start();
    w.closed.connect(() => fitter.stop());
    callDBus("org.kde.KWin", "/org/kde/KWin", "org.freedesktop.DBus.Properties", "Get", "org.kde.KWin.TabletModeManager", "tabletMode",
             tablet => {
        if (!tablet)
            return;
        // A moment later, once the prompt has the focus.
        const t = new QTimer();
        t.singleShot = true;
        t.timeout.connect(() => callDBus("org.kde.KWin", "/VirtualKeyboard", "org.freedesktop.DBus.Properties", "Get",
                                         "org.kde.kwin.VirtualKeyboard", "mode", mode => {
            if (mode !== 0)
                callDBus("org.kde.KWin", "/VirtualKeyboard", "org.kde.kwin.VirtualKeyboard", "forceActivate");
        }));
        t.start(300);
    });
});
