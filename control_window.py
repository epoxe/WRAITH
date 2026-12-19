"""W.R.A.I.T.H.'s local voice command editor; saving never sends game input."""
import tkinter as tk
from tkinter import ttk, messagebox
from controls import command_aliases, edit_command, delete_command, resolve_control

BG='#000000';GREEN='#36ff59'
MODS={'Shift_L':'shiftleft','Shift_R':'shiftright','Control_L':'ctrlleft','Control_R':'ctrlright','Alt_L':'altleft','Alt_R':'altright'}
SPECIAL={'Return':'enter','Escape':'esc','BackSpace':'backspace','space':'space','Prior':'pageup','Next':'pagedown','Delete':'delete','Insert':'insert','Caps_Lock':'capslock','minus':'-','equal':'=','bracketleft':'[','bracketright':']','backslash':'\\','semicolon':';','apostrophe':"'",'comma':',','period':'.','slash':'/','grave':'`'}

def captured_key(keysym):
    return MODS.get(keysym,SPECIAL.get(keysym,keysym.lower()))

def open_control_editor(parent,get_profile,save_profile):
    w=tk.Toplevel(parent);w.title('W.R.A.I.T.H. // CONTROL COMMANDS');w.geometry('970x650');w.minsize(780,590);w.configure(bg=BG)
    style=ttk.Style(w)
    style.configure('Wraith.Treeview',background=BG,fieldbackground=BG,foreground=GREEN,rowheight=30)
    style.configure('Wraith.Treeview.Heading',background=BG,foreground=GREEN)
    style.map('Wraith.Treeview',background=[('selected',GREEN)],foreground=[('selected',BG)])
    def label(p,text='',**kw):return tk.Label(p,text=text,bg=BG,fg=GREEN,anchor='w',**kw)
    def entry(p,var):return tk.Entry(p,textvariable=var,bg=BG,fg=GREEN,insertbackground=GREEN,highlightthickness=1,highlightbackground=GREEN,highlightcolor=GREEN)
    outer=ttk.Frame(w,padding=14);outer.pack(fill='both',expand=True)
    heading=ttk.Frame(outer);heading.pack(fill='x')
    label(heading,'CONTROL COMMANDS',font=('Courier New',21,'bold')).pack(side='left')
    ttk.Button(heading,text='CLOSE',command=w.destroy).pack(side='right')
    searchrow=ttk.Frame(outer);searchrow.pack(fill='x',pady=(10,5))
    label(searchrow,'SEARCH').pack(side='left')
    search=tk.StringVar();entry(searchrow,search).pack(side='left',fill='x',expand=True,padx=8)
    status=tk.StringVar()
    label(searchrow,textvariable=status).pack(side='right')
    middle=ttk.Frame(outer);middle.pack(fill='both',expand=True)
    tree=ttk.Treeview(middle,columns=('phrase','key','aliases'),show='headings',selectmode='browse',style='Wraith.Treeview',height=8)
    for col,title,width,stretch in [('phrase','Spoken command',240,True),('key','Key / hold',160,False),('aliases','Alternate phrases',350,True)]:
        tree.heading(col,text=title);tree.column(col,width=width,minwidth=90,stretch=stretch)
    scroll=ttk.Scrollbar(middle,orient='vertical',command=tree.yview);scroll.pack(side='right',fill='y');tree.configure(yscrollcommand=scroll.set);tree.pack(fill='both',expand=True)
    form=ttk.Frame(outer);form.pack(fill='x',pady=(12,5));form.columnconfigure(1,weight=1)
    phrase=tk.StringVar();binding=tk.StringVar()
    label(form,'SPOKEN COMMAND').grid(row=0,column=0,sticky='w',padx=(0,12),pady=4)
    phrase_entry=entry(form,phrase);phrase_entry.grid(row=0,column=1,columnspan=2,sticky='ew',pady=4)
    label(form,'ALTERNATE PHRASES').grid(row=1,column=0,sticky='nw',padx=(0,12),pady=4)
    aliases=tk.Text(form,height=3,wrap='word',bg=BG,fg=GREEN,insertbackground=GREEN,highlightbackground=GREEN,highlightcolor=GREEN,highlightthickness=1)
    aliases.grid(row=1,column=1,columnspan=2,sticky='ew',pady=4)
    label(form,'Separate phrases with semicolons or new lines.').grid(row=2,column=1,columnspan=2,sticky='w')
    label(form,'KEY BINDING').grid(row=3,column=0,sticky='w',padx=(0,12),pady=4)
    entry(form,binding).grid(row=3,column=1,sticky='ew',pady=4)
    label(form,'Examples: n   altleft+n   b@0.65 (hold 0.65 sec)').grid(row=4,column=1,columnspan=2,sticky='w')
    selected=None
    rows={}
    def refresh(*_):
        nonlocal rows
        binds,overrides=get_profile(); q=search.get().strip().casefold()
        tree.delete(*tree.get_children());rows={}
        for i,(name,key) in enumerate(sorted(binds.items())):
            alternate='; '.join(command_aliases(name,overrides))
            if q and q not in (name+' '+key+' '+alternate).casefold():continue
            iid=str(i);rows[iid]=name;tree.insert('','end',iid=iid,values=(name,key,alternate))
            if name==selected:tree.selection_set(iid)
        status.set(f'{len(rows)} / {len(binds)} commands')
    def new():
        nonlocal selected
        selected=None;tree.selection_remove(*tree.selection());phrase.set('');binding.set('');aliases.delete('1.0','end');phrase_entry.focus_set()
    def choose(*_):
        nonlocal selected
        picks=tree.selection()
        if not picks or picks[0] not in rows:return
        name=rows[picks[0]];binds,overrides=get_profile()
        if name not in binds:return
        selected=name;phrase.set(name);binding.set(binds[name]);aliases.delete('1.0','end');aliases.insert('1.0','; '.join(command_aliases(name,overrides)))
    def save():
        nonlocal selected
        try:
            import pydirectinput as driver
            binds,overrides=get_profile()
            binds,overrides,name=edit_command(binds,overrides,selected,phrase.get(),aliases.get('1.0','end-1c'),binding.get(),driver.KEYBOARD_MAPPING)
            save_profile(binds,overrides);selected=name;search.set('');refresh();status.set('Saved — active now')
        except Exception as exc:messagebox.showerror('Control command',str(exc),parent=w)
    def delete():
        if selected is None:return
        if not messagebox.askyesno('Delete command',f'Delete "{selected}" and its alternate phrases?',parent=w):return
        try:
            binds,overrides=get_profile()
            save_profile(*delete_command(binds,overrides,selected));new();refresh();status.set('Deleted')
        except Exception as exc:messagebox.showerror('Control command',str(exc),parent=w)
    def capture():
        dialog=tk.Toplevel(w);dialog.title('Capture key');dialog.configure(bg=BG);dialog.transient(w)
        label(dialog,'Press a key or chord.').pack(padx=20,pady=(18,5))
        label(dialog,'Escape cancels. For a hold, append @seconds.').pack(padx=20,pady=(0,8))
        ttk.Button(dialog,text='Cancel',command=dialog.destroy).pack(pady=(0,14))
        held=[]
        def press(event):
            sym=event.keysym
            if sym=='Escape':dialog.destroy();return 'break'
            key=captured_key(sym)
            if sym in MODS:
                if key not in held:held.append(key)
                return 'break'
            keys=held+[key]
            try:
                import pydirectinput as driver
                if any(k not in driver.KEYBOARD_MAPPING or driver.KEYBOARD_MAPPING[k] is None for k in keys):
                    raise ValueError('Unsupported key; type a binding instead.')
                binding.set('+'.join(keys));dialog.destroy()
            except Exception as exc:
                dialog.destroy();messagebox.showerror('Capture key',str(exc),parent=w)
            return 'break'
        def release(event):
            key=captured_key(event.keysym)
            if key in held:held.remove(key)
        dialog.bind('<KeyPress>',press);dialog.bind('<KeyRelease>',release);dialog.grab_set();dialog.focus_force()
    ttk.Button(form,text='CAPTURE KEY',command=capture).grid(row=3,column=2,padx=(8,0),pady=4)
    buttons=ttk.Frame(outer);buttons.pack(fill='x',pady=(8,4))
    for name,action in [('NEW',new),('SAVE COMMAND',save),('DELETE',delete)]:
        ttk.Button(buttons,text=name,command=action).pack(side='left',padx=(0,6))
    label(outer,'Commands execute only when armed and Star Citizen is foreground. Saving never sends a key.').pack(fill='x')
    tree.bind('<<TreeviewSelect>>',choose);search.trace_add('write',refresh);refresh()
    return w


def open_api_alias_editor(parent,get_profile,save_profile):
    """Only edit spoken aliases for mapped native API commands, never key codes."""
    from hybrid import BASE
    from core import DEFAULT
    w=tk.Toplevel(parent);w.title('W.R.A.I.T.H. // 5.0 COMMAND ALIASES');w.configure(bg=BG);w.geometry('740x430')
    outer=ttk.Frame(w,padding=16);outer.pack(fill='both',expand=True)
    ttk.Label(outer,text='5.0 API COMMAND ALIASES').pack(anchor='w')
    ttk.Label(outer,text='Choose a native command and edit alternate spoken phrases. No keyboard inputs are sent.').pack(anchor='w',pady=8)
    selected=tk.StringVar(value=next(iter(BASE)))
    combo=ttk.Combobox(outer,values=tuple(BASE),state='readonly',textvariable=selected);combo.pack(fill='x')
    api=tk.StringVar();ttk.Label(outer,textvariable=api).pack(anchor='w',pady=5)
    field=tk.Text(outer,height=6,bg=BG,fg=GREEN,insertbackground=GREEN);field.pack(fill='both',expand=True)
    ttk.Label(outer,text='Separate aliases with semicolons or new lines.').pack(anchor='w',pady=5)
    def refresh(*_):
        name=selected.get();binds,overrides=get_profile();api.set(BASE[name]);field.delete('1.0','end');field.insert('1.0','; '.join(command_aliases(name,overrides)))
    def save():
        name=selected.get();binds,overrides=get_profile()
        # Retain historical custom settings but validate only native commands.
        supported={k:binds.get(k,DEFAULT['bindings'][k]) for k in BASE}
        supported_aliases={k:v for k,v in overrides.items() if k in BASE}
        try:
            import pydirectinput as driver
            key=supported[name]
            _,new_aliases,_=edit_command(supported,supported_aliases,name,name,field.get('1.0','end-1c'),key,driver.KEYBOARD_MAPPING)
            save_profile(dict(binds,**{name:key}),dict(overrides,**{name:new_aliases[name]}));refresh()
            messagebox.showinfo('Aliases','Saved.',parent=w)
        except Exception as exc:messagebox.showerror('Aliases',str(exc),parent=w)
    combo.bind('<<ComboboxSelected>>',refresh);ttk.Button(outer,text='SAVE ALIASES',command=save).pack(side='left');ttk.Button(outer,text='CLOSE',command=w.destroy).pack(side='right');refresh();return w
