#!/usr/bin/env python3
"""Face unlock on the login screen (after a restart, a log out, Switch User), without a tap on "Log In" (owner, 2026-12-19).

Plasma's login manager has no slot for a face: its PAM stack runs when the login form is sent, and Gaze (put on that stack by
gaze-kde-pam enable-login) looks when the form is sent with an empty password. So the greeter sends an empty password by itself
while the prompts are on screen, that is after a touch, never with the clock alone: logging out while looking at the tablet
must not log in again. Three things of the login manager are in the way, and are changed here:

  src/daemon/Display.{h,cpp}   one check at a time, and a login sent meanwhile is dropped without an answer: a PIN sent during a look
                               now ends the look and is checked at once (with the camera covered a look takes 8 s: the owner waited
                               for it, 2026-12-20). A look that finds nobody is not a failed login: no message, no shake; the
                               greeter is told that it ended ("overdrive:face-ended").
  src/auth/Auth.{h,cpp}        abort(): the helper hears SIGTERM only after PAM has answered, so a look is ended with SIGKILL. Gaze
                               sees its client go and releases the camera.
  src/frontend/greeter/qml/Main.qml   the looks, one after the other, until something is typed or the prompts hide.

All of it only while face unlock is on (/etc/gaze/login-enabled, written by gaze-kde-pam). The other half is in PAM: see "--empty" in
ci/patch_pam.py. When a file has a layout this was not written for, none is changed: the login screen then works as before.

usage: patch_login.py <source tree of plasma-login-manager>
"""
import sys
from pathlib import Path

MARK = "// Surface Overdrive:"
FLAG = "/etc/gaze/login-enabled"
ENDED = "overdrive:face-ended"

CHANGES = {
    "src/auth/Auth.h": [
        ("""    void stop();
""", """    void stop();

    %s ends a helper that is inside PAM, where it does not hear stop() (ci/patch_login.py)
    void abort();
""" % MARK),
    ],
    "src/auth/Auth.cpp": [
        ("""void Auth::stop()
{
""", """void Auth::abort() %s see Auth.h
{
    if (d->child->state() != QProcess::NotRunning) {
        d->child->kill();
    }
}

void Auth::stop()
{
""" % MARK),
    ],
    "src/daemon/Display.h": [
        ("""    QPointer<QLocalSocket> m_socket;
""", """    QPointer<QLocalSocket> m_socket;

    %s an empty password while face unlock is on is a look at the face, not a login (ci/patch_login.py)
    void faceEnded();
    bool m_face{false};
    QPointer<QLocalSocket> m_faceSocket;
    // the look was ended for a login sent meanwhile, which waits for the helper to be gone
    bool m_faceAborted{false};
    bool m_waiting{false};
    QPointer<QLocalSocket> m_waitingSocket;
    QString m_waitingUser;
    QString m_waitingPassword;
    Session m_waitingSession;
""" % MARK),
    ],
    "src/daemon/Display.cpp": [
        ("""    // authenticate
    startAuth(user, password, session);
}
""", """    %s a look at the face (an empty password) says nothing when it fails; a login sent meanwhile ends it
    const bool face = password.isEmpty() && QFile::exists(QStringLiteral("%s"));
    if (m_face) {
        if (!face) {
            m_waiting = true;
            m_waitingSocket = socket;
            m_waitingUser = user;
            m_waitingPassword = password;
            m_waitingSession = session;
            if (!m_faceAborted) {
                m_faceAborted = true;
                m_auth->abort();
            }
        }
        return;
    }
    m_face = face;
    m_faceSocket = socket;

    // authenticate
    if (!startAuth(user, password, session) && face) {
        faceEnded();
    }
}

void Display::faceEnded()
{
    if (!m_face) {
        return;
    }
    m_face = false;
    m_faceAborted = false;
    if (m_faceSocket) {
        m_socketServer->informationMessage(m_faceSocket, QStringLiteral("%s"));
    }
    if (m_waiting) {
        m_waiting = false;
        const QString password = m_waitingPassword;
        m_waitingPassword.clear();
        if (m_waitingSocket) {
            login(m_waitingSocket, m_waitingUser, password, m_waitingSession);
        }
    }
}
""" % (MARK, FLAG, ENDED)),
        ("""    if (success) {
        qDebug() << "Authentication for user " << user << " successful";
""", """    if (m_faceAborted) {
        return; %s its helper is gone, whatever it said last: the login that ended the look decides
    }

    if (success) {
        m_face = false; // the session starts: nothing may end this helper any more
        qDebug() << "Authentication for user " << user << " successful";
""" % MARK),
        ("""    } else if (m_socket) {
        qDebug() << "Authentication for user " << user << " failed";
""", """    } else if (m_socket && !m_face) {
        qDebug() << "Authentication for user " << user << " failed";
"""),
        ("""    qWarning() << "Authentication information:" << info << message;

    if (!m_socket) {
""", """    qWarning() << "Authentication information:" << info << message;

    if (!m_socket || m_face) {
"""),
        ("""    qWarning() << "Authentication error:" << error << message;

    if (!m_socket) {
""", """    qWarning() << "Authentication error:" << error << message;

    if (!m_socket || m_face) {
"""),
        ("""    if (status != Auth::HELPER_AUTH_ERROR) {
        stop();
    }
""", """    if (m_face && (m_faceAborted || status == Auth::HELPER_AUTH_ERROR)) {
        %s what the helper said last can still be on its way through the socket
        QTimer::singleShot(150, this, &Display::faceEnded);
    } else if (status != Auth::HELPER_AUTH_ERROR) {
        stop();
    }
""" % MARK),
        ("""    // reset flag
    m_started = false;
""", """    // reset flag
    m_started = false;
    m_face = false;
    m_faceAborted = false;
    m_waiting = false;
    m_waitingPassword.clear();
"""),
    ],
    "src/frontend/greeter/qml/Main.qml": [
        ("""import Qt5Compat.GraphicalEffects
""", """import Qt5Compat.GraphicalEffects
import Qt.labs.folderlistmodel
"""),
        ("""            Qt.callLater(() => PlasmaLogin.GreeterState.activateWindow(loginScreenRoot.Window.window));
""", """            overdriveFace.touched = true;
            Qt.callLater(() => PlasmaLogin.GreeterState.activateWindow(loginScreenRoot.Window.window));
"""),
        ("""        function onInformationMessage(message) {
""", """        function onInformationMessage(message) {
            %s the end of a look at the face is not a message for the user
            if (message === "%s") {
                overdriveFace.ended();
                return;
            }
""" % (MARK, ENDED)),
        ("""        function onLoginSucceeded() {
            mainStack.opacity = 0;
""", """        function onLoginSucceeded() {
            overdriveFace.loggedIn = true;
            mainStack.opacity = 0;
"""),
        ("""    Timer {
        id: notificationResetTimer
""", """    %s face unlock (ci/patch_login.py). While the prompts are shown and nothing is typed, the login is sent with an empty
    // password again and again: Gaze looks at the face of the selected user, and only a match is answered as a login.
    FolderListModel {
        id: overdriveFaceOn
        folder: "file:///etc/gaze"
        nameFilters: ["login-enabled"]
        showDirs: false
    }
    // in front of everything, where it sees each touch and lets it through: the items of the prompts keep theirs to themselves
    Item {
        anchors.fill: parent
        z: 1000
        PointHandler { onActiveChanged: if (active) overdriveFace.touched = true }
    }
    Timer {
        id: overdriveFace
        property bool looking: false
        property bool loggedIn: false
        // a look that ends at once (no face enrolled, daemon not there): no more until the prompts are shown again
        property bool useless: false
        property double since: 0
        // somebody touched the screen or a key: a pointer that happens to lie there shows the prompts too, right after a log out
        property bool touched: false
        readonly property bool shown: loginScreenRoot.uiVisible
        onShownChanged: {
            useless = false;
            if (!shown) touched = false;
        }
        interval: 300
        running: overdriveFaceOn.count > 0 && shown && touched && mainStack.enabled && !looking && !loggedIn && !useless
                 && PlasmaLogin.GreeterState.loginState === PlasmaLogin.GreeterState.LoginState.UserList
                 && !userListComponent.showUsernamePrompt && PlasmaLogin.GreeterState.userListPassword === ""
        onTriggered: {
            looking = true;
            since = Date.now();
            PlasmaLogin.GreeterState.handleLoginRequest(userListComponent.userList.selectedUser, "");
        }
        function ended() {
            looking = false;
            useless = Date.now() - since < 700;
            // Enter on an empty password field is a look too, and it had switched the prompts off
            if (PlasmaLogin.GreeterState.userListPassword === "" && PlasmaLogin.GreeterState.userPromptPassword === "") {
                footer.enabled = true;
                mainStack.enabled = true;
                userListComponent.userList.opacity = 1;
            }
        }
    }

    Timer {
        id: notificationResetTimer
""" % MARK),
    ],
}


def patch(texts):
    """{path: text} changed, the same when already changed, None when a file does not look like the one this was written for."""
    out = {}
    for path, changes in CHANGES.items():
        text = texts[path]
        if not all(new in text for _, new in changes):
            for old, new in changes:
                if text.count(old) != 1:
                    return None
                text = text.replace(old, new)
        out[path] = text
    return out


def main(argv):
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    root = Path(argv[0])
    try:
        texts = {p: (root / p).read_text() for p in CHANGES}
    except OSError as e:
        print("WARNING: %s: no face unlock on the login screen by itself" % e)
        return 0
    new = patch(texts)
    if new is None:
        print("WARNING: the login manager changed, face unlock on the login screen needs a tap on Log In")
        return 0
    for p, text in new.items():
        (root / p).write_text(text)
        print("patched", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
