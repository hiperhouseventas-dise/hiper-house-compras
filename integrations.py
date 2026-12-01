import base64, io, json, zipfile, smtplib, ssl, re
from email.message import EmailMessage
import requests
from PIL import Image
from core import local, money

def photo_data(data):
    with Image.open(io.BytesIO(data)) as im:
        im.thumbnail((420,420)); b=io.BytesIO();im.convert('RGBA').save(b,'PNG');return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def import_ficha(data,category):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(x.file_size for x in z.infolist())>160*1024*1024:raise ValueError('Ficha demasiado grande.')
        m=json.loads(z.read('datos.json'));d=m['datos'];ref=m['archivos'].get('foto');photo=photo_data(z.read(ref)) if ref else ''
    def price(v):
        s=re.sub(r'[^0-9,.]','',str(v));
        if ',' in s and '.' in s: s=s.replace('.','').replace(',','.') if s.rfind(',')>s.rfind('.') else s.replace(',','')
        elif re.fullmatch(r'\d{1,3}([.,]\d{3})+',s):s=s.replace('.','').replace(',','')
        else:s=s.replace(',','.')
        return s
    return dict(code=d['codigo'],category=category,name=d['nombre'],model=d['modelo'],description=str(d.get('caracteristicas','')).split('\n')[0][:160],normal=price(d['normal']),offer=price(d['oferta']),photo=photo,available=True,visible=True)

def drive_token(cfg):
    r=requests.post('https://oauth2.googleapis.com/token',data={k:cfg[k] for k in ['client_id','client_secret','refresh_token']}|{'grant_type':'refresh_token'},timeout=15);r.raise_for_status();return r.json()['access_token']
def drive_backup(cfg,o,pdf,png):
    token=drive_token(cfg); headers={'Authorization':'Bearer '+token}
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('orden.pdf',pdf);z.writestr('orden.png',png);z.writestr('orden.json',json.dumps({k:v for k,v in o.items() if k not in ['token_hash','receipt','guide']},ensure_ascii=False,indent=2))
        if o.get('receipt'):z.writestr('comprobante.'+{'application/pdf':'pdf','image/png':'png','image/jpeg':'jpg'}[o['receipt_mime']],o['receipt'])
        if o.get('guide'):z.writestr('guia.'+{'application/pdf':'pdf','image/png':'png','image/jpeg':'jpg'}[o['guide_mime']],o['guide'])
    meta={'name':o['number']+'-v'+str(o['revision'])+'.zip','parents':[cfg['folder_id']]}
    import uuid
    b=uuid.uuid4().hex; body=(f'--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'+json.dumps(meta)+f'\r\n--{b}\r\nContent-Type: application/zip\r\n\r\n').encode()+data.getvalue()+f'\r\n--{b}--\r\n'.encode()
    r=requests.post('https://www.googleapis.com/upload/drive/v3/files',params={'uploadType':'multipart'},headers=headers|{'Content-Type':'multipart/related; boundary='+b},data=body,timeout=40)
    r.raise_for_status()
def notify(cfg,event,o):
    if not cfg:return
    msg=EmailMessage();msg['Subject']='HIPER HOUSE | '+event+' | '+o['number'];msg['From']=cfg['sender'];msg['To']=cfg['recipient'];msg.set_content(f'{event}\n{ o["number"]}\nEstado: {o["status"]}\nTotal: {money(o["total"])}\nConsulta el panel administrativo.')
    with smtplib.SMTP_SSL(cfg['host'],int(cfg.get('port',465)),timeout=15,context=ssl.create_default_context()) as s:
        s.login(cfg['username'],cfg['password']);s.send_message(msg)

def whatsapp(cfg,event,o):
    # Approved template with exactly three body variables: event, order number and status.
    if not cfg:return
    endpoint=f'https://graph.facebook.com/{cfg["api_version"]}/{cfg["phone_number_id"]}/messages'
    payload={'messaging_product':'whatsapp','to':cfg['recipient'],'type':'template','template':{'name':cfg['template_name'],'language':{'code':cfg.get('language','es')},'components':[{'type':'body','parameters':[{'type':'text','text':x} for x in [event,o['number'],o['status']]]}]}}
    r=requests.post(endpoint,json=payload,headers={'Authorization':'Bearer '+cfg['access_token']},timeout=15);r.raise_for_status()

def list_fichas(cfg):
    """Consulta exclusivamente la carpeta de fichas existente; no escribe en ella."""
    token=drive_token(cfg);headers={'Authorization':'Bearer '+token};page=None;out=[]
    folder=cfg['folder_id']
    if not re.fullmatch(r'[A-Za-z0-9_-]+',folder):raise ValueError('ID de carpeta inválido.')
    while True:
        params={'q':f"'{folder}' in parents and trashed = false and name contains 'HHFICHA_'",'fields':'nextPageToken,files(id,name,description)','pageSize':100}
        if page:params['pageToken']=page
        r=requests.get('https://www.googleapis.com/drive/v3/files',headers=headers,params=params,timeout=20);r.raise_for_status();data=r.json();out.extend(data.get('files',[]));page=data.get('nextPageToken')
        if not page:return out

def read_ficha(cfg,file_id):
    token=drive_token(cfg);headers={'Authorization':'Bearer '+token};url='https://www.googleapis.com/drive/v3/files/'+file_id
    r=requests.get(url,headers=headers,params={'fields':'parents,name,size'},timeout=15);r.raise_for_status();m=r.json()
    if cfg['folder_id'] not in m.get('parents',[]) or not m.get('name','').startswith('HHFICHA_') or int(m.get('size',0))>80*1024*1024:raise ValueError('Archivo fuera de biblioteca o demasiado grande.')
    r=requests.get(url,headers=headers,params={'alt':'media'},timeout=40);r.raise_for_status();return r.content
