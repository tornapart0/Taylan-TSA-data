import fcntl
import json
from pathlib import Path
import sys

import AppKit as A
from Foundation import NSObject, NSTimer

WORK = Path(__file__).resolve().parent
INK = A.NSColor.colorWithSRGBRed_green_blue_alpha_(.16, .13, .12, 1)
CREAM = A.NSColor.colorWithSRGBRed_green_blue_alpha_(.98, .93, .81, 1)


class CatView(A.NSImageView):
    def mouseDownCanMoveWindow(self):
        return True


class SpeechBubble(A.NSView):
    def mouseDownCanMoveWindow(self):
        return True

    def drawRect_(self, dirty):
        outline = [(0, 6), (6, 6), (6, 0), (232, 0), (232, 6), (239, 6),
                   (239, 17), (246, 17), (246, 11), (255, 11), (255, 29),
                   (246, 29), (246, 37), (239, 37), (239, 67), (232, 67),
                   (232, 73), (6, 73), (6, 67), (0, 67)]
        path = A.NSBezierPath.bezierPath()
        path.moveToPoint_(outline[0])
        for point in outline[1:]:
            path.lineToPoint_(point)
        path.closePath()
        INK.setFill()
        path.fill()
        CREAM.setFill()
        for rect in ((5, 10, 229, 53), (10, 5, 218, 63),
                     (229, 21, 14, 11), (241, 17, 9, 8)):
            A.NSBezierPath.fillRect_(A.NSMakeRect(*rect))


class Buddy(NSObject):
    def update_(self, timer):
        try:
            state = json.loads((WORK / "buddy-status.json").read_text())
            detail = state["detail"]
        except (OSError, ValueError, KeyError):
            detail = "Ready for a question."
        if detail != self.detail:
            self.detail = detail
            self.sprite.setToolTip_(detail)
            self.status_item.setTitle_(detail)
            self.message.setStringValue_(detail)

    def hide_(self, sender):
        A.NSApp.terminate_(None)


with (WORK / "buddy.lock").open("a") as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(0)
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
    rect = A.NSScreen.mainScreen().visibleFrame()
    window = A.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
        A.NSMakeRect(rect.origin.x + rect.size.width - 392, rect.origin.y + 16, 380, 128),
        A.NSWindowStyleMaskBorderless | A.NSWindowStyleMaskNonactivatingPanel,
        A.NSBackingStoreBuffered, False)
    window.setFloatingPanel_(True)
    window.setLevel_(A.NSFloatingWindowLevel)
    window.setCollectionBehavior_(A.NSWindowCollectionBehaviorCanJoinAllSpaces |
                                  A.NSWindowCollectionBehaviorFullScreenAuxiliary)
    window.setHidesOnDeactivate_(False)
    window.setMovableByWindowBackground_(True)
    window.setOpaque_(False)
    window.setBackgroundColor_(A.NSColor.clearColor())
    window.setHasShadow_(False)
    controller = Buddy.alloc().init()
    controller.detail = None

    image = A.NSImage.alloc().initWithContentsOfFile_(str(WORK / "buddy-cat.png"))
    if image is None:
        sys.exit("Could not open the desktop cat sprite.")
    sprite = CatView.alloc().initWithFrame_(A.NSMakeRect(252, 0, 128, 128))
    sprite.setImage_(image)
    sprite.setImageScaling_(A.NSImageScaleProportionallyUpOrDown)
    sprite.setAccessibilityLabel_("Offline Assistant cat")
    window.contentView().addSubview_(sprite)
    controller.sprite = sprite
    bubble = SpeechBubble.alloc().initWithFrame_(A.NSMakeRect(4, 37, 255, 73))
    message = A.NSTextField.wrappingLabelWithString_("")
    message.setFrame_(A.NSMakeRect(15, 10, 208, 52))
    message.setTextColor_(INK)
    message.setFont_(A.NSFont.fontWithName_size_("Menlo-Bold", 11))
    message.setMaximumNumberOfLines_(3)
    bubble.addSubview_(message)
    window.contentView().addSubview_positioned_relativeTo_(bubble, A.NSWindowBelow, sprite)
    controller.message = message

    menu = A.NSMenu.alloc().init()
    status = A.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("Ready", None, "")
    status.setEnabled_(False)
    menu.addItem_(status)
    hide = A.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("Hide buddy", "hide:", "")
    hide.setTarget_(controller)
    menu.addItem_(hide)
    sprite.setMenu_(menu)
    controller.status_item = status
    controller.update_(None)
    NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
        0.6, controller, "update:", None, True)
    if "--smoke-test" not in sys.argv:
        window.orderFrontRegardless()
        app.run()
    else:
        assert not window.isOpaque()
        assert message.stringValue()
        assert window.collectionBehavior() & A.NSWindowCollectionBehaviorCanJoinAllSpaces
        print("Transparent floating cat configured")
