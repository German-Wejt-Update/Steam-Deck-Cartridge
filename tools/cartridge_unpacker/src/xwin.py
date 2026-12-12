# Cartridge Unpacker - lists the windows on the desktop (X11 / XWayland) through libX11, Python stdlib only.
# Output: one line per window "<id>\t<WM_CLASS name>\t<WM_CLASS class>\t<title>". Exit 2 = no display.
import ctypes, ctypes.util, sys

lib = ctypes.util.find_library("X11")
if not lib:
    sys.exit(2)
X = ctypes.cdll.LoadLibrary(lib)
c_ulong, c_int, c_uint, c_char_p, c_void_p = ctypes.c_ulong, ctypes.c_int, ctypes.c_uint, ctypes.c_char_p, ctypes.c_void_p

class XClassHint(ctypes.Structure):
    _fields_ = [("res_name", c_void_p), ("res_class", c_void_p)]

X.XOpenDisplay.restype = c_void_p; X.XOpenDisplay.argtypes = [c_char_p]
X.XDefaultRootWindow.restype = c_ulong; X.XDefaultRootWindow.argtypes = [c_void_p]
X.XInternAtom.restype = c_ulong; X.XInternAtom.argtypes = [c_void_p, c_char_p, c_int]
X.XGetWindowProperty.argtypes = [c_void_p, c_ulong, c_ulong, ctypes.c_long, ctypes.c_long, c_int, c_ulong,
                                 ctypes.POINTER(c_ulong), ctypes.POINTER(c_int), ctypes.POINTER(c_ulong),
                                 ctypes.POINTER(c_ulong), ctypes.POINTER(c_void_p)]
X.XQueryTree.argtypes = [c_void_p, c_ulong, ctypes.POINTER(c_ulong), ctypes.POINTER(c_ulong),
                         ctypes.POINTER(ctypes.POINTER(c_ulong)), ctypes.POINTER(c_uint)]
X.XGetClassHint.argtypes = [c_void_p, c_ulong, ctypes.POINTER(XClassHint)]
X.XFree.argtypes = [c_void_p]
X.XSetErrorHandler.argtypes = [c_void_p]

ERR = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(lambda d, e: 0)    # a window may vanish while we look: ignore
X.XSetErrorHandler(ctypes.cast(ERR, c_void_p))

d = X.XOpenDisplay(None)
if not d:
    sys.exit(2)
root = X.XDefaultRootWindow(d)

def prop(w, name, typ, fmt_bytes):
    atom = X.XInternAtom(d, name.encode(), 1)
    if not atom:
        return None
    t, f, n, after, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    if X.XGetWindowProperty(d, w, atom, 0, 1 << 16, 0, typ, ctypes.byref(t), ctypes.byref(f),
                            ctypes.byref(n), ctypes.byref(after), ctypes.byref(data)) != 0 or not data.value:
        return None
    try:
        if fmt_bytes:
            return ctypes.string_at(data.value, n.value)
        return [ctypes.cast(data, ctypes.POINTER(c_ulong))[i] for i in range(n.value)]
    finally:
        X.XFree(data)

def info(w):
    h = XClassHint()
    name = cls = ""
    if X.XGetClassHint(d, w, ctypes.byref(h)):
        if h.res_name:
            name = ctypes.string_at(h.res_name).decode("utf-8", "replace"); X.XFree(h.res_name)
        if h.res_class:
            cls = ctypes.string_at(h.res_class).decode("utf-8", "replace"); X.XFree(h.res_class)
    utf8 = X.XInternAtom(d, b"UTF8_STRING", 0)
    t = prop(w, "_NET_WM_NAME", utf8, True) or prop(w, "WM_NAME", 0, True) or b""
    return name, cls, t.decode("utf-8", "replace").replace("\t", " ").replace("\n", " ")

def children(w):
    r, p, ch, n = c_ulong(), c_ulong(), ctypes.POINTER(c_ulong)(), c_uint()
    if not X.XQueryTree(d, w, ctypes.byref(r), ctypes.byref(p), ctypes.byref(ch), ctypes.byref(n)):
        return []
    out = [ch[i] for i in range(n.value)]
    if ch:
        X.XFree(ch)
    return out

wins = prop(root, "_NET_CLIENT_LIST", 33, False)             # 33 = XA_WINDOW; set by the window manager (KWin)
if not wins:                                                  # no window manager list: walk the tree (3 levels)
    wins, todo = [], [(root, 0)]
    while todo:
        w, depth = todo.pop()
        for c in children(w):
            if info(c)[0] or info(c)[1]:
                wins.append(c)
            elif depth < 2:
                todo.append((c, depth + 1))
for w in wins:
    n, c, t = info(w)
    print("%d\t%s\t%s\t%s" % (w, n, c, t))
