# Precision Transform LIVE - installer
# Drag this file into the Maya viewport (Maya 2022 or newer).

import hashlib
import json
import os
import sys
import urllib.request

import maya.cmds as cmds
import maya.mel as mel

REPO = "erenucum/precision-transform-live"
API = "https://api.github.com/repos/{repo}/commits/HEAD"
RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{name}"

MODULE = "precision_transform_autostart"
ICON = "precision_transform_live.png"
MARKER = b"PRECISION_TRANSFORM_AUTO_START"

STARTUP = """

# PRECISION_TRANSFORM_AUTO_START
import maya.utils

def _start_precision_transform():
    import precision_transform_autostart
    precision_transform_autostart.show()

maya.utils.executeDeferred(
    _start_precision_transform
)
"""

COMMAND = (
    "import precision_transform_autostart\n"
    "precision_transform_autostart.show()"
)


def get(url, accept=None):
    headers = {"User-Agent": "PrecisionTransformLive"}
    if accept:
        headers["Accept"] = accept
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read()


def download():
    try:
        ref = get(
            API.format(repo=REPO), "application/vnd.github.sha"
        ).decode("ascii").strip()
        if len(ref) != 40:
            ref = "HEAD"
    except Exception:
        ref = "HEAD"

    def fetch(name):
        return get(RAW.format(repo=REPO, ref=ref, name=name))

    info = json.loads(fetch("version.json").decode("utf-8-sig"))
    code = fetch(MODULE + ".py")

    if hashlib.sha256(code).hexdigest() != info["sha256"]:
        raise RuntimeError(
            "Download is incomplete. Try again in a few minutes."
        )

    compile(code.decode("utf-8"), MODULE + ".py", "exec")
    return info, code, fetch(ICON)


def keep_backup(path):
    """Copy an existing file aside, never over an older backup."""
    if not os.path.isfile(path):
        return
    with open(path, "rb") as handle:
        data = handle.read()
    number = 1
    while os.path.exists("{}.before_install_{}".format(path, number)):
        number += 1
    with open("{}.before_install_{}".format(path, number), "wb") as handle:
        handle.write(data)


def add_startup(scripts):
    path = os.path.join(scripts, "userSetup.py")
    current = b""
    if os.path.isfile(path):
        with open(path, "rb") as handle:
            current = handle.read()
    if MARKER in current:
        return
    keep_backup(path)
    # Append only: existing startup code stays as it is.
    with open(path, "ab") as handle:
        handle.write(STARTUP.encode("ascii"))


def add_shelf_button():
    top = mel.eval("global string $gShelfTopLevel; $x = $gShelfTopLevel;")
    shelf = cmds.tabLayout(top, query=True, selectTab=True)

    for child in cmds.shelfLayout(shelf, query=True, childArray=True) or []:
        if cmds.shelfButton(child, exists=True):
            if MODULE in (
                cmds.shelfButton(child, query=True, command=True) or ""
            ):
                return

    cmds.shelfButton(
        parent=shelf,
        image=ICON,
        label="Precision Transform",
        annotation="Precision Transform LIVE",
        command=COMMAND,
        sourceType="python"
    )


def install():
    if sys.version_info < (3, 7):
        raise RuntimeError("Maya 2022 or newer is required.")

    info, code, icon = download()

    scripts = cmds.internalVar(userScriptDir=True)
    icons = cmds.internalVar(userBitmapsDir=True)
    os.makedirs(scripts, exist_ok=True)
    os.makedirs(icons, exist_ok=True)

    target = os.path.join(scripts, MODULE + ".py")
    keep_backup(target)
    with open(target, "wb") as handle:
        handle.write(code)
    with open(os.path.join(icons, ICON), "wb") as handle:
        handle.write(icon)

    if scripts not in sys.path:
        sys.path.append(scripts)

    old = sys.modules.pop(MODULE, None)
    if old is not None and getattr(old, "_INSTANCE", None):
        old._INSTANCE.stop()

    import importlib
    importlib.invalidate_caches()
    importlib.import_module(MODULE).show()

    add_startup(scripts)
    add_shelf_button()
    return info["version"]


def onMayaDroppedPythonFile(*args):
    try:
        message = (
            "Installed: v{}\n\n"
            "Maya may ask once to verify userSetup.py. This is\n"
            "expected: the panel was added to Maya startup."
        ).format(install())
    except Exception as exc:
        message = "Installation failed:\n{}".format(exc)

    cmds.confirmDialog(
        title="Precision Transform LIVE",
        message=message,
        button=["OK"]
    )
