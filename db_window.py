"""Search/edit/import/export window using the application's existing Tk theme."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from captain_db import CATEGORIES

def open_database(parent,db):
    bg='#000000'; green='#36ff59'; panel=bg
    w=tk.Toplevel(parent); w.title("W.R.A.I.T.H. // Captain's Database"); w.geometry('900x620'); w.minsize(730,510); w.configure(bg=bg)
    style=ttk.Style(w); style.configure('Treeview',background=panel,fieldbackground=bg,foreground=green,rowheight=30); style.configure('Treeview.Heading',background=panel,foreground=green,bordercolor=green); style.map('Treeview.Heading',background=[('active',green)],foreground=[('active',bg)]); style.map('Treeview',background=[('selected',green)],foreground=[('selected',bg)])
    def label(p,t): return tk.Label(p,text=t,bg=bg,fg=green)
    top=ttk.Frame(w); top.pack(fill='x',padx=12,pady=10)
    label(top,"SEARCH").pack(side='left'); query=tk.StringVar(); tk.Entry(top,textvariable=query,bg=panel,fg=green,insertbackground=green).pack(side='left',fill='x',expand=True,padx=8)
    filt=tk.StringVar(value='All'); ttk.Combobox(top,textvariable=filt,values=('All',)+CATEGORIES,state='readonly',width=17).pack(side='left')
    mid=ttk.Frame(w); mid.pack(fill='both',expand=True,padx=12)
    tree=ttk.Treeview(mid,columns=('category','name','updated'),show='headings',selectmode='browse')
    for col,title,width in [('category','Category',135),('name','Name / subject',320),('updated','Updated (UTC)',195)]:
        tree.heading(col,text=title); tree.column(col,width=width,stretch=(col=='name'))
    scroll=ttk.Scrollbar(mid,orient='vertical',command=tree.yview); scroll.pack(side='right',fill='y');tree.configure(yscrollcommand=scroll.set);tree.pack(fill='both',expand=True)
    selected=None; records={}
    form=ttk.Frame(w); form.pack(fill='x',padx=12,pady=8)
    category=tk.StringVar(value='Notes');name=tk.StringVar()
    label(form,'Category').grid(row=0,column=0,sticky='w'); ttk.Combobox(form,textvariable=category,values=CATEGORIES,state='readonly',width=17).grid(row=0,column=1,sticky='w',padx=5)
    label(form,'Name').grid(row=0,column=2,sticky='w');tk.Entry(form,textvariable=name,bg=panel,fg=green,insertbackground=green).grid(row=0,column=3,sticky='ew',padx=5);form.grid_columnconfigure(3,weight=1)
    label(form,'Notes').grid(row=1,column=0,sticky='nw',pady=5); notes=tk.Text(form,height=5,wrap='word',bg=panel,fg=green,insertbackground=green);notes.grid(row=1,column=1,columnspan=3,sticky='ew',pady=5)
    status=tk.StringVar();tk.Label(w,textvariable=status,bg=bg,fg=green,anchor='w').pack(fill='x',padx=12)
    def refresh(*_):
        nonlocal records
        rows=db.rows(query.get(),None if filt.get()=='All' else filt.get())
        records={str(r['id']):r for r in rows};tree.delete(*tree.get_children())
        for ident,r in records.items():tree.insert('','end',iid=ident,values=(r['category'],r['name'],r['updated'][:19].replace('T',' ')))
        if selected is not None and str(selected) in records:tree.selection_set(str(selected))
        status.set(f'{len(rows)} records shown')
    def new():
        nonlocal selected
        selected=None;tree.selection_remove(*tree.selection());category.set('Notes');name.set('');notes.delete('1.0','end')
    def choose(*_):
        nonlocal selected
        picks=tree.selection()
        if not picks or picks[0] not in records:return
        r=records[picks[0]];selected=r['id'];category.set(r['category']);name.set(r['name']);notes.delete('1.0','end');notes.insert('1.0',r['notes'])
    def save():
        nonlocal selected
        try:
            if selected is None:selected=db.put(category.get(),name.get(),notes.get('1.0','end-1c'),True)
            else:db.edit(selected,category.get(),name.get(),notes.get('1.0','end-1c'))
            refresh();status.set('Saved.')
        except Exception as e:messagebox.showerror('Database',str(e),parent=w)
    def delete():
        if selected is not None and messagebox.askyesno('Delete record','Delete this saved record?',parent=w):
            try:db.remove(selected);new();refresh()
            except Exception as e:messagebox.showerror('Database',str(e),parent=w)
    def export():
        path=filedialog.asksaveasfilename(parent=w,defaultextension='.json',filetypes=[('JSON','*.json')],initialfile='wraith-intelligence.json')
        if path:
            try:db.export_file(path);status.set('Exported.')
            except Exception as e:messagebox.showerror('Database',str(e),parent=w)
    def import_():
        path=filedialog.askopenfilename(parent=w,filetypes=[('JSON','*.json')])
        if path and messagebox.askyesno('Import','Add records from this export? Existing matching records will not be overwritten.',parent=w):
            try:n=db.import_file(path);refresh();status.set(f'Imported {n} new records.')
            except Exception as e:messagebox.showerror('Database',str(e),parent=w)
    bottom=ttk.Frame(w);bottom.pack(fill='x',padx=12,pady=(0,10))
    for text,fn in [('New',new),('Save',save),('Delete',delete),('Refresh',refresh),('Export JSON',export),('Import JSON',import_)]:ttk.Button(bottom,text=text,command=fn).pack(side='left',padx=(0,4))
    query.trace_add('write',refresh);filt.trace_add('write',refresh);tree.bind('<<TreeviewSelect>>',choose)
    refresh()
    return w
