"""Windows client-area CRT glass. Native layered windows leave widgets interactive."""
import sys
import random
import tkinter as tk

KEY = '#ff00ff'

def raster(width, height, phase, seed=0):
    """Screen-space primitives, independent of individual widgets."""
    lines = [(0,y,width,y,'#000000',1) for y in range(1,height,3)]
    # A faint rolling refresh band and darker edges simulate the tube glass.
    y = int(phase*12) % max(1,height)
    lines += [(0,y,width,y,'#16552a',2), (0,y+3,width,y+3,'#000000',2)]
    for inset in (0,2,5):
        lines += [(inset,0,inset,height,'#000000',2), (width-1-inset,0,width-1-inset,height,'#000000',2)]
    if seed:
        rng=random.Random(seed)
        for _ in range(5):
            y=rng.randrange(max(1,height)); x=rng.randrange(max(1,width//3))
            lines.append((x,y,width,y,'#28783a',rng.randint(1,3)))
    return lines

class CRTGlass:
    def __init__(self, owner):
        import ctypes
        from ctypes import wintypes
        self.owner=owner; self.size=None; self.position=None; self.visible=False
        self.window=tk.Toplevel(owner); self.window.withdraw(); self.window.overrideredirect(True)
        self.window.transient(owner); self.window.configure(bg=KEY)
        self.canvas=tk.Canvas(self.window,bg=KEY,highlightthickness=0,bd=0); self.canvas.pack(fill='both',expand=True)
        self.window.attributes('-transparentcolor',KEY)
        self.window.update_idletasks()
        self.user=ctypes.windll.user32
        self.user.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT]; self.user.GetAncestor.restype=wintypes.HWND
        self.user.GetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int]; self.user.GetWindowLongW.restype=ctypes.c_long
        self.user.SetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int,ctypes.c_long]; self.user.SetWindowLongW.restype=ctypes.c_long
        self.user.SetLayeredWindowAttributes.argtypes=[wintypes.HWND,wintypes.DWORD,wintypes.BYTE,wintypes.DWORD]; self.user.SetLayeredWindowAttributes.restype=wintypes.BOOL
        self.hwnd=self.user.GetAncestor(self.window.winfo_id(),2) or self.window.winfo_id()
        self.native(90)
    def native(self,alpha):
        style=self.user.GetWindowLongW(self.hwnd,-20)
        self.user.SetWindowLongW(self.hwnd,-20,style|0x80000|0x20|0x08000000|0x80)
        if not self.user.SetLayeredWindowAttributes(self.hwnd,0xff00ff,alpha,3):
            raise OSError('Unable to configure CRT glass')
    def hide(self):
        if self.visible: self.window.withdraw(); self.visible=False
    def update(self,phase,seed):
        o=self.owner
        if not o.winfo_viewable(): self.hide(); return
        w,h=o.winfo_width(),o.winfo_height(); x,y=o.winfo_rootx(),o.winfo_rooty()
        if w<2 or h<2: self.hide(); return
        pos=(w,h,x,y)
        if pos!=self.position:
            # Signed absolute coordinates support secondary monitors.
            self.window.geometry(f'{w}x{h}+0+0')
            self.user.SetWindowPos.argtypes=[__import__('ctypes').wintypes.HWND,__import__('ctypes').wintypes.HWND,__import__('ctypes').c_int,__import__('ctypes').c_int,__import__('ctypes').c_int,__import__('ctypes').c_int,__import__('ctypes').c_uint]
            self.user.SetWindowPos(self.hwnd,None,x,y,w,h,0x14)
            self.position=pos
        if not self.visible:
            self.window.deiconify(); self.visible=True; self.native(90)
            self.user.SetWindowPos(self.hwnd,None,x,y,w,h,0x14)
        if self.size!=(w,h):
            self.canvas.delete('raster')
            for a,b,c,d,color,weight in raster(w,h,0)[:len(range(1,h,3))]:
                self.canvas.create_line(a,b,c,d,fill=color,width=weight,tags='raster')
            self.size=(w,h)
        self.canvas.delete('motion')
        for a,b,c,d,color,weight in raster(w,h,phase,seed)[len(range(1,h,3)):]:
            self.canvas.create_line(a,b,c,d,fill=color,width=weight,tags='motion')
        self.native(125 if seed else 90)

class CRTScreens:
    def __init__(self,root):
        self.root=root; self.glass={}; self.failed=False
    def update(self,enabled,phase,seed):
        if sys.platform!='win32' or self.failed: return
        try:
            if not enabled:
                for g in self.glass.values(): g.hide()
                return
            owners=[self.root]+[w for w in self.root.winfo_children() if isinstance(w,tk.Toplevel) and w not in [g.window for g in self.glass.values()]]
            for owner in list(self.glass):
                if not owner.winfo_exists(): self.glass.pop(owner)
            for owner in owners:
                if owner.winfo_viewable() and owner not in self.glass: self.glass[owner]=CRTGlass(owner)
                if owner in self.glass: self.glass[owner].update(phase,seed)
        except (tk.TclError,OSError):
            self.failed=True
            for g in self.glass.values():
                try: g.window.destroy()
                except tk.TclError: pass
