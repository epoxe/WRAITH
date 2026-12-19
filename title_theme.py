"""Native title bars for the Tk windows. Preserve standard window behavior."""
import ctypes
import sys
from pathlib import Path

def apply_colors(hwnd,set_attribute):
    # DWM uses COLORREF (0x00BBGGRR). Unsupported attributes return HRESULT.
    for attribute,value in ((20,1),(35,0),(36,0x59ff36),(34,0x59ff36)):
        arg=ctypes.c_uint32(value)
        set_attribute(hwnd,attribute,ctypes.byref(arg),ctypes.sizeof(arg))

def install(root):
    if sys.platform!='win32':return
    try:
        from PIL import Image,ImageTk
        with Image.open(Path(__file__).with_name('reaper.webp')) as img:
            root.theme_icon=ImageTk.PhotoImage(img.convert('RGB').resize((64,64),Image.Resampling.LANCZOS),master=root)
        root.iconphoto(True,root.theme_icon)
    except Exception:pass
    try:
        from ctypes.wintypes import HWND,DWORD
        ancestor=ctypes.windll.user32.GetAncestor
        ancestor.argtypes=[HWND,ctypes.c_uint];ancestor.restype=HWND
        setter=ctypes.windll.dwmapi.DwmSetWindowAttribute
        setter.argtypes=[HWND,DWORD,ctypes.c_void_p,DWORD]
        setter.restype=ctypes.c_long
    except (AttributeError,OSError):return
    def paint(w):
        try:
            if not w.winfo_exists() or w.overrideredirect():return
            handle=ancestor(w.winfo_id(),2)
            if handle:apply_colors(handle,setter)
        except Exception:return
    def mapped(event):
        w=event.widget
        if hasattr(w,'winfo_toplevel') and w==w.winfo_toplevel():
            w.after_idle(paint,w)
    root.bind_all('<Map>',mapped,add='+')
    root.after_idle(paint,root)
