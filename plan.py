"""Official ChatGPT plan OAuth, single account, Windows DPAPI storage."""
import base64, hashlib, json, secrets, time, uuid, webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, urlsplit, parse_qs
import threading

ISSUER='https://auth.openai.com'
RESOURCE='https://api.openai.com/v1'
TOKEN=ISSUER+'/api/accounts/oauth/token'
SCOPE='openid profile email offline_access resource.invoke chatgpt.tokens.use.direct'
PERMISSION='chatgpt.tokens.use.direct'

def challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).decode().rstrip('=')

def callback_values(path,state):
    u=urlsplit(path); q=parse_qs(u.query)
    if u.path!='/auth/callback' or len(q.get('state',[]))!=1 or not secrets.compare_digest(q['state'][0],state): return None
    if 'error' in q: raise RuntimeError('Authorization declined or unavailable.')
    if len(q.get('code',[]))!=1 or len(q.get('client_id',[]))>1: raise RuntimeError('Invalid authorization callback.')
    return q['code'][0],q.get('client_id',[''])[0]

def collect(events, metadata=None):
    parts=[]; completed=False
    for event in events:
        if event.type=='response.output_text.delta': parts.append(event.delta)
        elif event.type in ('response.failed','response.incomplete','error'):
            raise RuntimeError('ChatGPT request did not complete. Check plan usage or model availability.')
        elif event.type=='response.completed':
            completed=True
            if metadata is not None: metadata['model']=getattr(getattr(event,'response',None),'model',None)
    if not completed or not ''.join(parts).strip(): raise RuntimeError('No completed ChatGPT response.')
    return ''.join(parts)

class Plan:
    def __init__(self,home):
        self.home=home; self.path=home/'chatgpt.dpapi'; self.lock=threading.RLock(); self.data={}
        # Hold a Windows file lock for the application's lifetime to prevent refresh races.
        import msvcrt
        self._lock_file=open(home/'chatgpt.lock','a+b')
        self._lock_file.seek(0); self._lock_file.write(b'0'); self._lock_file.flush(); self._lock_file.seek(0)
        try: msvcrt.locking(self._lock_file.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            self._lock_file.close(); raise RuntimeError('Another EPOXE account session is running.') from None
        if self.path.exists():
            import win32crypt
            self.data=json.loads(win32crypt.CryptUnprotectData(self.path.read_bytes(),None,None,None,0)[1])
        if not self.data.get('host'):
            self.data['host']='urn:uuid:'+str(uuid.uuid4()); self.save()
    def save(self):
        import win32crypt
        blob=win32crypt.CryptProtectData(json.dumps(self.data).encode(),'EPOXE AI',None,None,None,1)
        tmp=self.path.with_suffix('.tmp'); tmp.write_bytes(blob); tmp.replace(self.path)
    def token_request(self,fields):
        import requests
        r=requests.post(TOKEN,data={**fields,'resource':RESOURCE},timeout=25,allow_redirects=False)
        if r.status_code!=200: raise RuntimeError(f'ChatGPT authorization failed (HTTP {r.status_code}). Reconnect your account.')
        return r.json()
    def sign_in(self):
        with self.lock:
            state=secrets.token_urlsafe(32); nonce=secrets.token_urlsafe(32); verifier=secrets.token_urlsafe(64)
            result=[]
            class Handler(BaseHTTPRequestHandler):
                def setup(self):
                    super().setup(); self.connection.settimeout(5)
                def log_message(self,*args): pass
                def do_GET(self):
                    try: val=callback_values(self.path,state)
                    except RuntimeError as e: result.append(e); val=False
                    if val is None: self.send_error(400); return
                    if val: result.append(val)
                    self.send_response(200); self.send_header('Content-Type','text/plain; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b'Return to EPOXE AI to see the authorization result.')
            with HTTPServer(('127.0.0.1',0),Handler) as server:
                server.timeout=1; redirect=f'http://127.0.0.1:{server.server_port}/auth/callback'; old=self.data.get('client_id'); client=old or 'dynamic_agent_client'
                params=dict(client_id=client,ext_agent_host_id=self.data['host'],response_type='code',redirect_uri=redirect,scope=SCOPE,resource=RESOURCE,state=state,nonce=nonce,code_challenge_method='S256',code_challenge=challenge(verifier))
                if not old: params['agent_name_hint']='EPOXE AI'
                if self.data.get('id_token'): params['id_token_hint']=self.data['id_token']
                if not webbrowser.open(ISSUER+'/api/accounts/authorize?'+urlencode(params)): raise RuntimeError('Could not open sign-in browser.')
                deadline=time.monotonic()+300
                while not result and time.monotonic()<deadline: server.handle_request()
            if not result: raise RuntimeError('Sign-in timed out.')
            if isinstance(result[0],Exception): raise result[0]
            code,issued=result[0]; issued=issued or old
            if not issued or issued=='dynamic_agent_client' or (old and issued!=old): raise RuntimeError('Invalid client registration.')
            if not old: self.data['client_id']=issued; self.save()
            t=self.token_request(dict(grant_type='authorization_code',client_id=issued,code=code,code_verifier=verifier,redirect_uri=redirect))
            import jwt
            token=t['id_token']; header=jwt.get_unverified_header(token)
            if header.get('alg')!='RS256' or not header.get('kid'): raise RuntimeError('Invalid identity token header.')
            key=jwt.PyJWKClient(ISSUER+'/.well-known/jwks.json',timeout=10).get_signing_key_from_jwt(token)
            identity=jwt.decode(token,key.key,algorithms=['RS256'],issuer=ISSUER,audience=issued,options={'require':['iss','aud','sub','exp','iat','nonce']},leeway=5)
            if identity['nonce']!=nonce or not identity['sub'] or (self.data.get('sub') and self.data['sub']!=identity['sub']): raise RuntimeError('Identity verification failed.')
            self.data.update(sub=identity['sub'],email=identity.get('email') if identity.get('email_verified') is True else '',id_token=token)
            self.accept(t,initial=True); return self.status()
    def accept(self,t,initial=False):
        self.data.update(access_token=t.get('access_token',''),refresh_token=t.get('refresh_token','' if initial else self.data.get('refresh_token','')),scope=t.get('scope','' if initial else self.data.get('scope','')),expiry=time.time()+float(t.get('expires_in',0)))
        self.save()
    def status(self):
        if PERMISSION in self.data.get('scope','').split() and self.data.get('access_token'): return 'Using ChatGPT plan — '+(self.data.get('email') or 'connected account')
        return 'ChatGPT plan not connected or permission not granted.'
    def access(self):
        with self.lock:
            if PERMISSION not in self.data.get('scope','').split() or not self.data.get('access_token'): raise RuntimeError('Click Continue with ChatGPT and authorize plan usage.')
            if time.time()+90>=self.data.get('expiry',0):
                if not self.data.get('refresh_token'): raise RuntimeError('Reconnect ChatGPT.')
                self.accept(self.token_request(dict(grant_type='refresh_token',client_id=self.data['client_id'],refresh_token=self.data['refresh_token'])))
            if PERMISSION not in self.data.get('scope','').split() or not self.data.get('access_token'): raise RuntimeError('Plan permission missing.')
            return self.data['access_token']
    def models(self):
        import requests
        r=requests.get(RESOURCE+'/models',headers={'Authorization':'Bearer '+self.access()},timeout=20,allow_redirects=False)
        if r.status_code!=200: raise RuntimeError(f'Model discovery failed (HTTP {r.status_code}). Check ChatGPT usage.')
        return [m for m in r.json().get('models',[]) if m.get('visibility')=='list' and m.get('slug')]
    def ask(self,kwargs,preferred='auto'):
        from openai import OpenAI
        models=self.models(); slugs=[m['slug'] for m in models]
        if not slugs: raise RuntimeError('No eligible ChatGPT models found.')
        model=preferred if preferred in slugs else slugs[0]
        client=OpenAI(api_key=self.access(),base_url=RESOURCE,max_retries=0,timeout=90)
        try:
            with client.responses.create(model=model,store=False,stream=True,**kwargs) as events:
                metadata={}; answer=collect(events,metadata)
                self.last_model=metadata.get('model') or 'Model undisclosed'
                return answer
        except Exception as e:
            # Never print server payloads or credentials to the UI.
            raise RuntimeError(f'ChatGPT request unavailable ({type(e).__name__}). Check usage, sign-in or model support.') from None
        finally: client.close()
    def sign_out(self):
        import requests
        confirmed=False
        with self.lock:
            try:
                refresh=self.data.get('refresh_token')
                if refresh:
                    d=requests.get(ISSUER+'/.well-known/openid-configuration',timeout=10).json(); endpoint=d['revocation_endpoint']
                    if urlsplit(endpoint).scheme=='https' and urlsplit(endpoint).hostname=='auth.openai.com':
                        confirmed=requests.post(endpoint,data={'token':refresh,'token_type_hint':'refresh_token','client_id':self.data['client_id']},timeout=15,allow_redirects=False).status_code==200
            except Exception: pass
            finally:
                for k in ('access_token','refresh_token','id_token','scope','expiry'): self.data.pop(k,None)
                self.save()
        return 'Signed out locally.'+('' if confirmed else ' Remote revocation not confirmed; disconnect EPOXE in ChatGPT settings.')
