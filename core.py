import hashlib, secrets, json, re
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from zoneinfo import ZoneInfo
from sqlalchemy import (create_engine, MetaData, Table, Column, String, Integer, Text, LargeBinary, select, insert, update, delete, func)
from sqlalchemy.exc import IntegrityError
from product_images import order_photo

TZ=ZoneInfo('America/La_Paz')
STATES=['PENDIENTE DE PAGO','PAGADO | EN PROCESO DE ENVIO','PAGADO | ENVIADO','ENTREGADO AL CLIENTE','VENCIDA','ANULADA']
RESERVED='EN RESERVA'
RESERVATION_EXPIRED='RESERVA VENCIDA'
RESERVATIONS=(RESERVED,RESERVATION_EXPIRED)
DELIVERY=['RECOJO EN TIENDA EN ORURO.','ENVIO POR TRANSPORTADORA','ENVIO DIRECTO A DOMICILIO.']
FIELDS=['nombre','ci','celular','ciudad','razon','nit','modalidad','destino','direccion']
M=MetaData()
products=Table('products',M,Column('code',String(80),primary_key=True),Column('category',String(120),nullable=False),Column('name',Text,nullable=False),Column('model',Text,nullable=False),Column('description',Text,nullable=False),Column('normal',Integer,nullable=False),Column('offer',Integer,nullable=False),Column('photo',Text,nullable=False),Column('available',Integer,nullable=False),Column('visible',Integer,nullable=False))
counter=Table('counter',M,Column('id',Integer,primary_key=True),Column('value',Integer,nullable=False))
orders=Table('orders',M,Column('number',String(80),primary_key=True),Column('token_hash',String(64),unique=True,nullable=False),Column('created',String(40),nullable=False),Column('expires',String(40),nullable=False),Column('updated',String(40),nullable=False),Column('status',String(100),nullable=False),Column('revision',Integer,nullable=False),Column('customer',Text,nullable=False),Column('items',Text,nullable=False),Column('total',Integer,nullable=False),Column('paid',Integer,nullable=False),Column('receipt',LargeBinary),Column('receipt_mime',String(80)),Column('receipt_revision',Integer),Column('logistics',Text,nullable=False,server_default='{}'),Column('guide',LargeBinary),Column('guide_mime',String(80)))
history=Table('history',M,Column('id',Integer,primary_key=True,autoincrement=True),Column('number',String(80),nullable=False),Column('time',String(40),nullable=False),Column('actor',String(80),nullable=False),Column('event',String(120),nullable=False),Column('snapshot',Text,nullable=False))

def now(): return datetime.now(timezone.utc)
def stamp(dt=None): return (dt or now()).astimezone(timezone.utc).isoformat()
def local(s): return datetime.fromisoformat(s).astimezone(TZ).strftime('%d/%m/%Y %H:%M:%S')
def money(c): return 'Bs. '+f'{Decimal(c)/100:,.2f}'.replace(',','_').replace('.',',').replace('_','.')
def cents(v):
    try:
        d=Decimal(str(v).strip())
        if not d.is_finite() or d<0 or d>10000000: raise ValueError()
        return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    except (InvalidOperation,ValueError): raise ValueError('Precio inválido.')
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def dump(x): return json.dumps(x,ensure_ascii=False)
def effective(row):
    # Keep the original persisted status vocabulary (PostgreSQL CHECK constraint).
    # A pending order with a verified positive partial balance represents a reservation.
    if row['status']==STATES[0] and 0<row.get('paid',0)<row['total']:
        return RESERVATION_EXPIRED if now()>=datetime.fromisoformat(row['expires']) else RESERVED
    # A receipt can only be stored before expiry by receipt(). Keep it pending until reviewed.
    if row['status']==STATES[0] and not row.get('receipt') and now()>=datetime.fromisoformat(row['expires']): return STATES[4]
    return row['status']
def decoded(r,admin=False):
    if not r: return None
    d=dict(r);d['customer']=json.loads(d['customer']);d['items']=json.loads(d['items']);d['status']=effective(d);d['logistics']=json.loads(d.get('logistics') or '{}')
    if not admin:
        d['logistics'].pop('internal_note',None)
        if d['status'] not in STATES[1:4]:
            d['logistics']={};d['guide']=None;d['guide_mime']=None
    return d

def clean_customer(d):
    out={k:str(d.get(k,'')).strip()[:500] for k in FIELDS}
    if not all(out[k] for k in ['nombre','ci','celular','ciudad']): raise ValueError('Completa todos los campos obligatorios.')
    if out['modalidad'] not in DELIVERY: raise ValueError('Selecciona una modalidad de entrega.')
    if out['modalidad']==DELIVERY[0]:
        out['destino']=''; out['direccion']=''
    else:
        if not out['destino']: raise ValueError('Completa 7. CIUDAD DEL ENVIO.')
        if out['modalidad']==DELIVERY[2] and not out['direccion']: raise ValueError('Completa 8. DIRECCION DE ENTREGA.')
    if not re.fullmatch(r'[+0-9 ()-]{7,30}',out['celular']): raise ValueError('Número de celular inválido.')
    return out

class Store:
    def __init__(self,url):
        if url.startswith('postgres://'): url=url.replace('postgres://','postgresql+psycopg://',1)
        if url.startswith('postgresql://'): url=url.replace('postgresql://','postgresql+psycopg://',1)
        self.engine=create_engine(url,pool_pre_ping=True)
        M.create_all(self.engine)
        try:
            with self.engine.begin() as c: c.execute(insert(counter).values(id=1,value=999))
        except IntegrityError: pass
    def catalog(self,all=False):
        with self.engine.connect() as c:
            q=select(products).order_by(products.c.category,products.c.name)
            return [dict(r) for r in c.execute(q if all else q.where(products.c.visible==1)).mappings()]
    def save_product(self,p,create_only=False):
        d={k:str(p.get(k,'')).strip() for k in ['code','category','name','model','description','photo']}
        if not all(d[k] for k in ['code','category','name','model']): raise ValueError('Código, categoría, nombre y modelo son obligatorios.')
        if len(d['code'])>80 or len(d['category'])>120: raise ValueError('Código o categoría demasiado largo.')
        d['normal']=cents(p['normal']);d['offer']=cents(p['offer'])
        if not 0<d['offer']<=d['normal']: raise ValueError('El precio de oferta debe ser positivo y no superar el normal.')
        d.update(available=int(bool(p.get('available',True))),visible=int(bool(p.get('visible',True))))
        with self.engine.begin() as c:
            if c.execute(select(products.c.code).where(products.c.code==d['code'])).first():
                if create_only:raise ValueError('El código ya existe. Selecciona el producto para editarlo.')
                c.execute(update(products).where(products.c.code==d['code']).values(**d))
            else: c.execute(insert(products).values(**d))
    def _items(self,c,cart,old=None):
        old={i['code']:i for i in (old or [])}; result=[]
        for code,qty in cart.items():
            qty=int(qty)
            if qty<=0: continue
            if qty>10000: raise ValueError('Cantidad demasiado grande.')
            p=c.execute(select(products).where(products.c.code==code).with_for_update()).mappings().first()
            if not p or not p['available'] or not p['visible']:
                if code not in old or qty>old[code]['qty']: raise ValueError(f'Producto no disponible: {code}')
            line=dict(old[code]) if code in old else {k:p[k] for k in ['code','name','model','description','offer','category']}
            if code not in old:line['photo']=order_photo(p['photo'])
            line.update(qty=qty,subtotal=qty*line['offer']);result.append(line)
        if not result: raise ValueError('Selecciona al menos un producto.')
        total=sum(i['subtotal'] for i in result)
        if total>2_000_000_000:raise ValueError('Importe máximo superado.')
        return result,total
    def _log(self,c,d,actor,event):
        snapshot={k:v for k,v in d.items() if k not in ['receipt','token_hash','guide']}
        c.execute(insert(history).values(number=d['number'],time=stamp(),actor=actor,event=event,snapshot=dump(snapshot)))
    def create(self,customer,cart):
        customer=clean_customer(customer); token=secrets.token_urlsafe(32)
        with self.engine.begin() as c:
            n=c.execute(update(counter).where(counter.c.id==1).values(value=counter.c.value+1).returning(counter.c.value)).scalar_one()
            items,total=self._items(c,cart); t=now(); number=f'OC-{t.astimezone(TZ):%m%d%y}-{n}'
            d=dict(number=number,token_hash=digest(token),created=stamp(t),expires=stamp(t+timedelta(hours=2)),updated=stamp(t),status=STATES[0],revision=1,customer=dump(customer),items=dump(items),total=total,paid=0)
            c.execute(insert(orders).values(**d)); self._log(c,d,'Cliente','Creación')
        return number,token
    def _get(self,c,number,token=None,admin=False,lock=False):
        q=select(orders).where(orders.c.number==number)
        if not admin:
            if not token: raise PermissionError('Acceso no autorizado.')
            q=q.where(orders.c.token_hash==digest(token))
        if lock:q=q.with_for_update()
        r=c.execute(q).mappings().first()
        if not r: raise PermissionError('Orden no encontrada o acceso no autorizado.')
        return dict(r)
    def get(self,number,token=None,admin=False):
        with self.engine.connect() as c: return decoded(self._get(c,number,token,admin),admin=admin)
    def list(self):
        with self.engine.connect() as c: return [decoded(r,admin=True) for r in c.execute(select(orders).order_by(orders.c.created.desc())).mappings()]
    def dashboard_rows(self):
        # Do not load payment receipts, guide binaries, access tokens or customer PII.
        q=select(orders.c.number,orders.c.created,orders.c.expires,orders.c.status,orders.c.total,orders.c.paid,orders.c.receipt.is_not(None).label('receipt')).order_by(orders.c.created.desc())
        with self.engine.connect() as c:
            result=[]
            for r in c.execute(q).mappings():
                d=dict(r);d['status']=effective(d);result.append(d)
            return result
    def delete_test_order(self,number,confirmation,expected_updated,confirmed=False):
        if not confirmed or confirmation.strip()!=number:
            raise ValueError('Confirma que es una prueba y escribe el número exacto.')
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True)
            if r['updated']!=expected_updated:
                raise ValueError('La orden cambió. Recarga y verifica los datos antes de eliminarla.')
            if c.execute(select(history.c.id).where(history.c.number==number,history.c.event.like('Pago de reserva:%'))).first():
                raise ValueError('Una orden con anticipos registrados no puede eliminarse. Anula y documenta el tratamiento del dinero.')
            c.execute(delete(history).where(history.c.number==number))
            result=c.execute(delete(orders).where(orders.c.number==number))
            if result.rowcount!=1:raise ValueError('No se pudo eliminar la orden seleccionada.')
        # The global sequence is deliberately untouched.
    def events(self,number):
        with self.engine.connect() as c: return [dict(r) for r in c.execute(select(history).where(history.c.number==number).order_by(history.c.id)).mappings()]
    def _write(self,c,raw,values,actor,event):
        values.update(updated=stamp()); c.execute(update(orders).where(orders.c.number==raw['number']).values(**values)); self._log(c,{**raw,**values},actor,event)
    def edit(self,number,customer,cart,revision,token=None,admin=False):
        with self.engine.begin() as c:
            r=self._get(c,number,token,admin,True); s=effective(r)
            if r['revision']!=revision: raise ValueError('La orden cambió. Recarga antes de editar.')
            if s not in ([STATES[0],STATES[1],STATES[4]] if admin else [STATES[0]]) or (not admin and r['receipt']): raise ValueError('No se permite editar en este estado.')
            items,total=self._items(c,cart,json.loads(r['items'])); d=clean_customer(customer)
            # Preserve payment amount; any difference must be reconciled manually before shipment.
            self._write(c,r,dict(customer=dump(d),items=dump(items),total=total,revision=revision+1,status=s), 'Administrador' if admin else 'Cliente','Modificación')
    def extend(self,number,hours):
        if not 0<hours<=8760: raise ValueError('Duración inválida.')
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True)
            if effective(r) not in [STATES[0],STATES[4],*RESERVATIONS]: raise ValueError('Solo se amplían órdenes pendientes, vencidas o reservadas.')
            expiry=max(now(),datetime.fromisoformat(r['expires']))+timedelta(hours=hours)
            self._write(c,r,dict(expires=stamp(expiry),status=STATES[0],revision=r['revision']+1),'Administrador','Ampliación de reserva' if r['paid'] else 'Ampliación de validez')
    def set_reservation_deadline(self,number,expected_updated,*,days=None,deadline=None,availability_confirmed=False):
        """Change only the reservation deadline; keep verified payments and order identity."""
        if (days is None)==(deadline is None):
            raise ValueError('Selecciona una sola modalidad de plazo.')
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True)
            if r['updated']!=expected_updated:
                raise ValueError('La orden cambió. Recarga antes de modificar el plazo.')
            t=now()
            previous=datetime.fromisoformat(r['expires'])
            if effective(r) not in RESERVATIONS:
                raise ValueError('Solo se puede modificar el plazo de una reserva.')
            if previous<=t and not availability_confirmed:
                raise ValueError('Confirma la disponibilidad de los productos antes de reactivar.')
            base=max(t,previous)
            if days is not None:
                if type(days) is not int or not 1<=days<=365:
                    raise ValueError('Introduce entre 1 y 365 días adicionales.')
                expiry=base+timedelta(days=days)
            else:
                if not isinstance(deadline,datetime) or deadline.utcoffset() is None:
                    raise ValueError('Selecciona una fecha y hora válidas.')
                expiry=deadline.astimezone(timezone.utc)
            if not t<expiry<=base+timedelta(days=365):
                raise ValueError('La fecha debe ser futura y no superar el plazo máximo permitido.')
            if expiry==previous:
                return
            revision=r['revision']+1
            values=dict(expires=stamp(expiry),revision=revision)
            # A deadline-only change does not invalidate an otherwise current receipt.
            if r['receipt'] and r['receipt_revision']==r['revision']:
                values['receipt_revision']=revision
            self._write(c,r,values,'Administrador',
                'Plazo de reserva: '+local(r['expires'])+' → '+local(stamp(expiry)))
    def reservation_payment(self,number,amount,days,expected_updated,availability_confirmed=False):
        """Register a NEW verified bank payment, not the cumulative amount."""
        if type(amount) is not int or amount<=0:
            raise ValueError('El nuevo pago debe ser mayor a cero.')
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True);s=effective(r)
            if r['updated']!=expected_updated:raise ValueError('La orden cambió. Recarga antes de registrar otro pago.')
            if s not in (STATES[0],STATES[4],*RESERVATIONS):
                raise ValueError('No se pueden registrar anticipos en este estado.')
            if amount>r['total']-r['paid']:raise ValueError('El pago supera el saldo pendiente.')
            cumulative=r['paid']+amount
            if s==STATES[4] and cumulative==r['total']:
                raise ValueError('Reactiva primero la orden vencida sin reserva.')
            needs_term=s in (STATES[0],STATES[4],RESERVATION_EXPIRED)
            if needs_term and not availability_confirmed:
                raise ValueError('Confirma la disponibilidad de los productos.')
            expiry=r['expires']
            if needs_term and cumulative<r['total']:
                if type(days) is not int or not 1<=days<=365:
                    raise ValueError('El plazo de reserva debe estar entre 1 y 365 días.')
                expiry=stamp(now()+timedelta(days=days))
            revision=r['revision']+1
            mime=r['receipt_mime'] if r['receipt'] else ''
            if r['receipt']:
                if mime not in ('application/pdf','image/png','image/jpeg'):
                    raise ValueError('Formato del comprobante no reconocido.')
                # Use the existing private assets table, inside the same transaction.
                # Reject reusing an identical already-confirmed receipt for this order.
                previous=c.execute(select(history.c.snapshot).where(history.c.number==number,history.c.event.like('Pago de reserva:%'))).scalars()
                for snap in previous:
                    prev=json.loads(snap)
                    key='respay:'+digest(number+':'+str(prev['revision']))
                    data=c.execute(select(assets.c.data).where(assets.c.name==key)).scalar()
                    if data is not None and bytes(data)==bytes(r['receipt']):
                        raise ValueError('Este comprobante ya fue confirmado anteriormente.')
                key='respay:'+digest(number+':'+str(revision))
                c.execute(insert(assets).values(name=key,data=r['receipt']))
            target=STATES[1] if cumulative==r['total'] else STATES[0]
            self._write(c,r,dict(paid=cumulative,status=target,expires=expiry,revision=revision,
                receipt=None,receipt_mime=None,receipt_revision=None),'Administrador',
                'Pago de reserva: '+money(amount)+' | '+(mime or 'sin comprobante'))
    def reservation_receipts(self,number):
        """Administrative-only caller; never expose archived receipts via the client route."""
        with self.engine.connect() as c:
            result=[]
            rows=c.execute(select(history).where(history.c.number==number,history.c.event.like('Pago de reserva:%')).order_by(history.c.id)).mappings()
            for e in rows:
                revision=json.loads(e['snapshot'])['revision']
                key='respay:'+digest(number+':'+str(revision))
                data=c.execute(select(assets.c.data).where(assets.c.name==key)).scalar()
                result.append(dict(id=e['id'],time=e['time'],event=e['event'],data=data,mime=e['event'].rsplit(' | ',1)[-1]))
            return result
    def receipt(self,number,token,data,mime,revision):
        if not data or len(data)>10*1024*1024: raise ValueError('Comprobante máximo de 10 MB.')
        if not ((mime=='application/pdf' and data.startswith(b'%PDF-')) or (mime=='image/png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or (mime=='image/jpeg' and data.startswith(b'\xff\xd8\xff'))): raise ValueError('Solo PDF, PNG o JPG válidos.')
        with self.engine.begin() as c:
            r=self._get(c,number,token,lock=True)
            if effective(r) not in (STATES[0],RESERVED) or revision!=r['revision']: raise ValueError('Orden vencida o modificada; consulta la versión vigente.')
            if r['receipt']: raise ValueError('Ya existe un comprobante pendiente de revisión.')
            self._write(c,r,dict(receipt=data,receipt_mime=mime,receipt_revision=revision),'Cliente','Comprobante recibido')
    def save_logistics(self,number,fields,guide=None,mime=None,remove=False,expected_updated=None):
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True)
            if effective(r) not in STATES[1:4]: raise ValueError('Los datos logísticos se registran después de confirmar el pago.')
            if expected_updated is not None and r['updated']!=expected_updated: raise ValueError('La orden cambió. Recarga antes de guardar.')
            pickup=json.loads(r['customer'])['modalidad']==DELIVERY[0]
            keys=['pickup_date','pickup_hours','customer_note','internal_note','delivered_at'] if pickup else ['carrier','tracking_number','dispatched_at','estimated_date','customer_note','internal_note','delivered_at']
            d={k:str(fields.get(k,'')).strip()[:1500] for k in keys}
            for k in ['pickup_date','estimated_date','dispatched_at','delivered_at']:
                if d.get(k):
                    fmt='%d/%m/%Y %H:%M' if k in ('dispatched_at','delivered_at') else '%d/%m/%Y'
                    try:datetime.strptime(d[k],fmt)
                    except ValueError:raise ValueError('Fecha inválida. Usa DD/MM/AAAA y, cuando corresponda, HH:MM.')
            if d.get('delivered_at') and effective(r)!=STATES[3]:raise ValueError('Registra la entrega real después de marcar la orden como entregada.')
            values={'logistics':dump(d)}
            if pickup or remove:
                values.update(guide=None,guide_mime=None)
            elif guide is not None:
                if not guide or len(guide)>10*1024*1024:raise ValueError('La guía debe pesar como máximo 10 MB.')
                if not ((mime=='application/pdf' and guide.startswith(b'%PDF-')) or (mime=='image/png' and guide.startswith(b'\x89PNG\r\n\x1a\n')) or (mime=='image/jpeg' and guide.startswith(b'\xff\xd8\xff'))):raise ValueError('Guía inválida. Usa PDF, PNG o JPG.')
                values.update(guide=guide,guide_mime=mime)
            self._write(c,r,values,'Administrador','Datos logísticos actualizados')

    def transition(self,number,target,paid=None,note='',expected_updated=None):
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True); s=effective(r)
            if expected_updated is not None and r['updated']!=expected_updated:raise ValueError('La orden cambió. Recarga y revisa los datos vigentes.')
            allowed={STATES[0]:[STATES[1],STATES[5]],STATES[1]:[STATES[2],STATES[5]],STATES[2]:[STATES[3]],STATES[3]:[],STATES[4]:[STATES[5]],STATES[5]:[],RESERVED:[STATES[5]],RESERVATION_EXPIRED:[STATES[5]]}
            if target not in allowed[s]: raise ValueError('Cambio de estado no permitido.')
            p=r['paid'] if paid is None else paid
            if target in [STATES[1],STATES[2]] and p!=r['total']: raise ValueError('Verifica y concilia el importe antes de continuar.')
            if target==STATES[5] and r['paid'] and not note.strip(): raise ValueError('Registra motivo y tratamiento del pago.')
            d=json.loads(r.get('logistics') or '{}')
            if target==STATES[2] and json.loads(r['customer'])['modalidad']!=DELIVERY[0] and not d.get('dispatched_at'):
                d['dispatched_at']=now().astimezone(TZ).strftime('%d/%m/%Y %H:%M')
            if target==STATES[3]:d['delivered_at']=now().astimezone(TZ).strftime('%d/%m/%Y %H:%M')
            self._write(c,r,dict(status=target,paid=p,revision=r['revision']+1,logistics=dump(d)),'Administrador','Estado: '+target+(' | '+note if note else ''))
    def reconcile(self,number,paid,note):
        if not note.strip(): raise ValueError('Indica el motivo de la conciliación.')
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True)
            if effective(r)!=STATES[1]: raise ValueError('Solo para órdenes pagadas en preparación.')
            self._write(c,r,dict(paid=paid),'Administrador','Conciliación: '+note)
    def reject_receipt(self,number,note,expected_updated=None):
        if not note.strip(): raise ValueError('Indica el motivo.')
        with self.engine.begin() as c:
            r=self._get(c,number,admin=True,lock=True)
            if expected_updated is not None and r['updated']!=expected_updated:raise ValueError('La orden cambió. Recarga y revisa el comprobante vigente.')
            if effective(r) not in (STATES[0],*RESERVATIONS) or not r['receipt']: raise ValueError('No hay comprobante pendiente.')
            self._write(c,r,dict(receipt=None,receipt_mime=None,receipt_revision=None),'Administrador','Comprobante rechazado: '+note)

assets=Table('assets',M,Column('name',String(80),primary_key=True),Column('data',LargeBinary,nullable=False))
def put_asset(store,name,data):
    with store.engine.begin() as c:
        if c.execute(select(assets.c.name).where(assets.c.name==name)).first(): c.execute(update(assets).where(assets.c.name==name).values(data=data))
        else:c.execute(insert(assets).values(name=name,data=data))
def get_asset(store,name):
    with store.engine.connect() as c:return c.execute(select(assets.c.data).where(assets.c.name==name)).scalar()
