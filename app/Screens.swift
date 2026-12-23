// Screens.swift (one module, the same file in Mantra Browser and Coordinator): where a window opens. Two rules of Marko's:
// 22.12.2026: a new window opens on the MacBook Pro's own screen. 23.12.2026: "When I open the window and put it on BenQ so I
// work, you are taking my window ... You don't grab my windows." So the built-in screen is only for the very first opening;
// after that the place he gave it wins, on any screen, and a window that is on the screen is never moved.
import AppKit

enum Screens {
    struct Screen { let frame: NSRect, visible: NSRect, builtIn: Bool }

    /// `saved`: he has had this window before, `f` is where he left it. It stays exactly there while any part of it is on a
    /// screen; when its screen is gone it comes to the nearest one, fitted. Not saved: the middle of the built-in screen,
    /// fitted (lid closed: the first screen). `screens` as in NSScreen.screens.
    static func frame(_ f: NSRect, saved: Bool, on screens: [Screen]) -> NSRect {
        if saved && screens.contains(where: { $0.frame.intersects(f) }) { return f }
        let near = screens.min { away(f, $0.frame) < away(f, $1.frame) }
        guard let to = saved ? near : (screens.first { $0.builtIn } ?? screens.first) else { return f }
        let v = to.visible
        var r = f
        r.size.width = min(f.width, v.width); r.size.height = min(f.height, v.height)
        if !saved { r.origin = NSPoint(x: v.midX - r.width / 2, y: v.midY - r.height / 2) }
        r.origin.x = max(v.minX, min(v.maxX - r.width, r.origin.x))
        r.origin.y = max(v.minY, min(v.maxY - r.height, r.origin.y))
        return r
    }

    /// The gap between two rectangles, squared.
    private static func away(_ a: NSRect, _ b: NSRect) -> CGFloat {
        let x = max(0, a.minX - b.maxX, b.minX - a.maxX), y = max(0, a.minY - b.maxY, b.minY - a.maxY)
        return x * x + y * y
    }

    static func isBuiltIn(_ sc: NSScreen) -> Bool {
        guard let n = sc.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber else { return false }
        return CGDisplayIsBuiltin(CGDirectDisplayID(n.uint32Value)) != 0
    }

    private static func put(_ w: NSWindow, saved: Bool) {
        let f = frame(w.frame, saved: saved, on: NSScreen.screens.map { Screen(frame: $0.frame, visible: $0.visibleFrame, builtIn: isBuiltIn($0)) })
        if f != w.frame { w.setFrame(f, display: true) }
    }

    /// Once, when the window is built: his saved place, or the built-in screen when there is none. Remembers it from here on.
    static func open(_ w: NSWindow, name: String) {
        put(w, saved: w.setFrameUsingName(name))
        w.setFrameAutosaveName(name)
    }

    /// Before every show. On the screen or in the Dock: hands off. Closed before: only a place whose screen is gone changes.
    static func beforeShow(_ w: NSWindow) {
        if !w.isVisible && !w.isMiniaturized { put(w, saved: true) }
    }
}
