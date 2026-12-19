"""Local-only game credentials; never serialize a secret into app settings."""
import ctypes
from ctypes import wintypes as w

TARGET='WRAITH/StarCitizen5/Telemetry'
_session_secret=None

class CredentialStorageError(RuntimeError):
    """Safe diagnostic without passphrase or raw exception text."""

def clean_secret(secret):
    secret=secret.strip()
    if not secret or len(secret)>128 or not secret.isascii() or any(ord(c)<32 or ord(c)>126 for c in secret):
        raise ValueError('Enter a printable game passphrase (maximum 128 characters).')
    return secret

def _safe_error(exc):
    code=getattr(exc,'winerror',None)
    if not isinstance(code,int):
        args=getattr(exc,'args',())
        code=args[0] if args and isinstance(args[0],int) else None
    return type(exc).__name__+(f' (Windows error {code})' if code is not None else '')

# Direct Windows Credential Manager API for installations where pywin32
# is unavailable or its wrapper rejects the input. Same generic target.
class _Credential(ctypes.Structure):
    _fields_=[('Flags',w.DWORD),('Type',w.DWORD),('TargetName',w.LPWSTR),
              ('Comment',w.LPWSTR),('LastWritten',w.FILETIME),
              ('CredentialBlobSize',w.DWORD),('CredentialBlob',ctypes.POINTER(ctypes.c_ubyte)),
              ('Persist',w.DWORD),('AttributeCount',w.DWORD),('Attributes',ctypes.c_void_p),
              ('TargetAlias',w.LPWSTR),('UserName',w.LPWSTR)]

def _native_api():
    api=ctypes.WinDLL('Advapi32.dll',use_last_error=True)
    api.CredWriteW.argtypes=[ctypes.POINTER(_Credential),w.DWORD]
    api.CredWriteW.restype=w.BOOL
    api.CredReadW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ctypes.POINTER(ctypes.POINTER(_Credential))]
    api.CredReadW.restype=w.BOOL
    api.CredFree.argtypes=[ctypes.c_void_p];api.CredFree.restype=None
    return api

def _native_write(secret):
    api=_native_api()
    data=secret.encode('utf-16-le')
    blob=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
    item=_Credential(Type=1,TargetName=TARGET,CredentialBlobSize=len(data),
                     CredentialBlob=ctypes.cast(blob,ctypes.POINTER(ctypes.c_ubyte)),
                     Persist=2,UserName='StarCitizen')
    try:
        if not api.CredWriteW(ctypes.byref(item),0):raise ctypes.WinError(ctypes.get_last_error())
    finally:ctypes.memset(blob,0,len(blob))

def _native_read():
    api=_native_api();item=ctypes.POINTER(_Credential)()
    if not api.CredReadW(TARGET,1,0,ctypes.byref(item)):
        code=ctypes.get_last_error()
        if code==1168:return ''
        raise ctypes.WinError(code)
    try:
        data=ctypes.string_at(item.contents.CredentialBlob,item.contents.CredentialBlobSize)
        return data.decode('utf-16-le')
    finally:api.CredFree(item)

def _read_persistent():
    try:
        import win32cred
        try:value=win32cred.CredRead(TARGET,win32cred.CRED_TYPE_GENERIC,0)['CredentialBlob']
        except Exception as exc:
            if getattr(exc,'winerror',None)==1168:return ''
            raise
        return value.decode('utf-16-le') if isinstance(value,bytes) else value
    except Exception as first:
        try:return _native_read()
        except Exception as second:
            raise CredentialStorageError(_safe_error(first)+' / '+_safe_error(second)) from None

def load_secret():
    if _session_secret is not None:return _session_secret
    return _read_persistent()

def save_secret(secret):
    secret=clean_secret(secret)
    try:
        import win32cred
        win32cred.CredWrite({'Type':win32cred.CRED_TYPE_GENERIC,'TargetName':TARGET,'CredentialBlob':secret.encode('utf-16-le'),'Persist':win32cred.CRED_PERSIST_LOCAL_MACHINE,'UserName':'StarCitizen'},0)
    except Exception as first:
        try:_native_write(secret)
        except Exception as second:
            raise CredentialStorageError(_safe_error(first)+' / '+_safe_error(second)) from None

def save_for_connection(secret):
    """A valid passphrase always works for this process even if storage fails.
    Return (persisted, safe diagnostic); a failed save never writes plaintext.
    """
    global _session_secret
    secret=clean_secret(secret)
    _session_secret=secret
    try:
        save_secret(secret)
        if _read_persistent()!=secret:raise CredentialStorageError('Credential read-back did not match')
        return True,''
    except Exception as exc:
        return False,str(exc) if isinstance(exc,CredentialStorageError) else _safe_error(exc)

def metadata(secret,header='authorization',bearer=True):
    if header!='authorization' or not bearer:raise ValueError('Invalid authentication header')
    if not secret or secret!=secret.strip() or clean_secret(secret)!=secret:raise ValueError('Invalid game passphrase')
    return ((header,'Bearer '+secret),)
