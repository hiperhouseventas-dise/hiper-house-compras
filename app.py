import streamlit as st
import io, os, html, hmac, hashlib, json, base64, re, time
from PIL import Image
from openpyxl import Workbook, load_workbook
from core import Store, STATES, DELIVERY, money, local, cents, get_asset, put_asset
from documents import pdf_order,png_order
from confirmation import purchase_screen
from dashboard import dashboard
from order_management import orders_list
from payments import payments_admin, payment_controls
from shipping import shipping_admin, shipping_controls, PREP
from integrations import photo_data,import_ficha,drive_backup,notify,whatsapp,list_fichas,read_ficha

st.set_page_config(page_title='HIPER HOUSE | Compras',page_icon='🛒',layout='centered')
st.markdown('''<style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@900&display=swap');.hh-title{background:#171717;color:#ff7900;padding:14px;text-align:center;border-radius:8px;font-weight:850;letter-spacing:1px;font-size:24px}.hh-title-purchase{font-family:Inter,"Arial Black",Arial,sans-serif;font-weight:900;font-size:clamp(1.65rem,5vw,2.15rem);line-height:1.15;letter-spacing:.5px}.hh-brand-info{color:#777;font-size:.875rem;line-height:1.25;margin:0}.hh-brand-info div{margin:0;padding:0}.hh-normal{color:#aaa;font-size:.85rem;position:relative;display:inline-block;margin-right:12px}.hh-normal:after{content:'';position:absolute;left:-2px;right:-2px;top:50%;height:1.4px;background:#aaa;transform:rotate(-13deg)}.hh-offer{color:#ed710c;font-size:1.05rem;font-weight:800}.hh-name{font-size:.93rem;font-weight:800}.hh-small{font-size:.82rem;line-height:1.35}.hh-sold{color:white;background:#c62828;padding:3px 8px;border-radius:4px;font-weight:bold;font-size:.78rem}input[placeholder="OBLIGATORIO"]::placeholder,input[placeholder="OPCIONAL"]::placeholder,textarea[placeholder="OBLIGATORIO"]::placeholder,textarea[placeholder="OPCIONAL"]::placeholder{color:#d0d0d0!important;opacity:1;font-size:.70rem;font-weight:400;letter-spacing:0}
/* Only the product selection controls in the customer's purchase form. */
[class*="st-key-hh_customer_product_actions_"] [data-testid="stNumberInput"] label,
[class*="st-key-hh_customer_product_actions_"] [data-testid="stNumberInput"] label p{
    color:#d00000!important;
    font-weight:900!important;
    font-size:.95rem!important;
    text-transform:uppercase;
}
[class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"]{padding-bottom:7px}
[class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"] button{
    background:linear-gradient(180deg,rgba(255,255,255,.48) 0%,rgba(255,255,255,.10) 43%,transparent 44%),linear-gradient(180deg,#8bff36 0%,#42f600 44%,#22cf00 79%,#139b00 100%)!important;
    border:2px solid #25a600!important;
    border-radius:12px!important;
    min-height:3rem;
    padding:.45rem .65rem;
    color:#fff!important;
    font-family:Inter,"Arial Black",Arial,sans-serif!important;
    font-size:clamp(1rem,3.1vw,1.25rem)!important;
    font-weight:900!important;
    box-shadow:inset 0 2px 2px rgba(255,255,255,.85),inset 0 -3px 4px rgba(0,70,0,.28),0 5px 0 #086500,0 8px 9px rgba(0,0,0,.22)!important;
    transition:filter .15s,transform .15s,box-shadow .15s;
}
[class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"] button p{
    font-family:Inter,"Arial Black",Arial,sans-serif!important;
    font-size:clamp(1rem,3.1vw,1.25rem)!important;
    font-weight:900!important;
    color:#fff!important;
    line-height:1.2!important;
    white-space:normal!important;
    text-align:center;
    margin:0!important;
    -webkit-text-stroke:.7px #165000;
    paint-order:stroke fill;
    text-shadow:0 1px 0 #176200,0 2px 0 #176200,0 3px 3px rgba(0,0,0,.44);
}
[class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"] button:not(:disabled):hover{filter:brightness(1.08)}
[class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"] button:not(:disabled):active{
    transform:translateY(4px);
    box-shadow:inset 0 2px 2px rgba(255,255,255,.8),0 1px 0 #086500,0 3px 4px rgba(0,0,0,.20)!important;
}
[class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"] button:focus-visible{outline:3px solid #174d00;outline-offset:3px}
@media(prefers-reduced-motion:reduce){
    [class*="st-key-hh_customer_product_actions_"] [data-testid="stButton"] button{transition:none!important}
}
/* Orange 3D elegant finish button, scoped to the customer form. */
.st-key-hh_finalize_category_btn{padding:4px 0 12px}
.st-key-hh_finalize_category_btn [data-testid="stButton"] button{
    background:linear-gradient(180deg,rgba(255,255,255,.32) 0%,rgba(255,255,255,.08) 42%,transparent 43%),linear-gradient(180deg,#ffb64f 0%,#ff8900 45%,#e36100 100%)!important;
    border:2px solid #db6500!important;
    border-radius:12px!important;
    min-height:3.1rem;
    padding:.48rem .7rem;
    color:#fff!important;
    font-family:Inter,"Arial Black",Arial,sans-serif!important;
    font-weight:900!important;
    box-shadow:inset 0 2px 2px rgba(255,255,255,.8),inset 0 -3px 4px rgba(120,40,0,.2),0 5px 0 #ac4500,0 8px 10px rgba(0,0,0,.18)!important;
    transition:filter .15s,transform .15s,box-shadow .15s;
}
.st-key-hh_finalize_category_btn [data-testid="stButton"] button p{
    font-family:Inter,"Arial Black",Arial,sans-serif!important;
    font-size:clamp(.85rem,2.6vw,1.05rem)!important;
    font-weight:900!important;
    color:#fff!important;
    line-height:1.2!important;
    text-align:center;
    white-space:normal!important;
    margin:0!important;
    -webkit-text-stroke:.45px #993900;
    paint-order:stroke fill;
    text-shadow:0 1px 0 #993900,0 2px 0 #993900,0 3px 3px rgba(0,0,0,.22);
}
.st-key-hh_finalize_category_btn [data-testid="stButton"] button:not(:disabled):hover{filter:brightness(1.08)}
.st-key-hh_finalize_category_btn [data-testid="stButton"] button:not(:disabled):active{
    transform:translateY(4px);
    box-shadow:inset 0 2px 2px rgba(255,255,255,.75),0 1px 0 #ac4500,0 3px 4px rgba(0,0,0,.18)!important;
}
.st-key-hh_finalize_category_btn [data-testid="stButton"] button:focus-visible{outline:3px solid #7a2f00;outline-offset:3px}
@media(prefers-reduced-motion:reduce){
    .st-key-hh_finalize_category_btn [data-testid="stButton"] button{transition:none!important}
}
/* Navigation buttons for the customer purchase form. */
.st-key-hh_finalize_category_btn [data-testid="stVerticalBlock"],
.st-key-hh_review_cart_btn [data-testid="stVerticalBlock"]{gap:.2rem!important}
.hh-purchase-choice-hint{color:inherit;font-family:Inter,Arial,sans-serif;font-size:clamp(.78rem,2.4vw,.9rem);line-height:1.25;font-weight:900;text-align:center;margin:0;padding:0 0 2px}
.st-key-hh_review_cart_btn{padding:4px 0 12px}
.st-key-hh_review_cart_btn [data-testid="stButton"] button{
    background:linear-gradient(180deg,rgba(255,255,255,.22) 0%,rgba(255,255,255,.05) 42%,transparent 43%),linear-gradient(180deg,#555 0%,#282828 48%,#171717 100%)!important;
    border:2px solid #111!important;border-radius:12px!important;min-height:3.1rem;padding:.48rem .7rem;color:#fff!important;
    font-family:Inter,"Arial Black",Arial,sans-serif!important;font-weight:900!important;
    box-shadow:inset 0 2px 2px rgba(255,255,255,.25),0 5px 0 #050505,0 8px 10px rgba(0,0,0,.22)!important;
    transition:filter .15s,transform .15s,box-shadow .15s;
}
.st-key-hh_review_cart_btn [data-testid="stButton"] button p{
    font-family:Inter,"Arial Black",Arial,sans-serif!important;font-size:clamp(.85rem,2.6vw,1.05rem)!important;font-weight:900!important;
    color:#fff!important;line-height:1.2!important;text-align:center;white-space:normal!important;margin:0!important;
    -webkit-text-stroke:.45px #111;paint-order:stroke fill;text-shadow:0 1px 0 #000,0 2px 0 #000,0 3px 3px rgba(0,0,0,.45);
}
.st-key-hh_review_cart_btn [data-testid="stButton"] button:not(:disabled):hover{filter:brightness(1.14)}
.st-key-hh_review_cart_btn [data-testid="stButton"] button:not(:disabled):active{transform:translateY(4px);box-shadow:inset 0 2px 2px rgba(255,255,255,.25),0 1px 0 #050505,0 3px 4px rgba(0,0,0,.18)!important}
.st-key-hh_review_cart_btn [data-testid="stButton"] button:focus-visible{outline:3px solid #ef710c;outline-offset:3px}
.st-key-hh_review_cart_btn [data-testid="stButton"] button:disabled{opacity:.5;cursor:not-allowed}
@media(prefers-reduced-motion:reduce){.st-key-hh_review_cart_btn [data-testid="stButton"] button{transition:none!important}}
.st-key-hh_generate_order{padding:5px 2px 16px}
.st-key-hh_generate_order button{
    font-family:'Inter','Arial Black',Arial,sans-serif!important;
    color:#fff!important;
    background:linear-gradient(180deg,rgba(255,255,255,.58) 0%,rgba(255,255,255,.14) 43%,transparent 44%),linear-gradient(180deg,#8bff36 0%,#3cf300 43%,#22ce00 78%,#139a00 100%)!important;
    border:2px solid #25a600!important;
    border-radius:18px!important;
    box-shadow:inset 0 2px 2px rgba(255,255,255,.9),inset 0 -3px 5px rgba(0,70,0,.3),0 8px 0 #086500,0 12px 13px rgba(0,0,0,.24);
    min-height:5.2rem;
    padding:.65rem .7rem;
    white-space:normal!important;
    text-align:center;
    transition:filter .15s,transform .15s,box-shadow .15s;
}
.st-key-hh_generate_order button p{
    font-family:'Inter','Arial Black',Arial,sans-serif!important;
    font-size:clamp(.88rem,2.6vw,1.24rem)!important;
    font-weight:900!important;
    color:#fff!important;
    line-height:1.28!important;
    margin:0!important;
    white-space:normal!important;
    text-align:center;
    -webkit-text-stroke:.6px #111;
    paint-order:stroke fill;
    text-shadow:0 1px 1px rgba(0,0,0,.32);
}
.st-key-hh_generate_order button strong{
    display:block;
    font-family:inherit!important;
    color:#ffed00!important;
    font-weight:900!important;
    font-size:clamp(1.1rem,3.5vw,1.65rem)!important;
    line-height:1.2!important;
    margin-bottom:3px;
    -webkit-text-stroke:.6px #111;
    paint-order:stroke fill;
}
@keyframes hh-order-press{
    0%,64%,90%,100%{transform:translateY(0);box-shadow:inset 0 2px 2px rgba(255,255,255,.9),inset 0 -3px 5px rgba(0,70,0,.3),0 8px 0 #086500,0 12px 13px rgba(0,0,0,.24)}
    76%{transform:translateY(5px);box-shadow:inset 0 2px 2px rgba(255,255,255,.9),inset 0 -3px 5px rgba(0,70,0,.3),0 3px 0 #086500,0 5px 6px rgba(0,0,0,.20)}
}
.st-key-hh_generate_order button:not(:disabled){animation:hh-order-press 2.5s ease-in-out infinite}
.st-key-hh_generate_order button:not(:disabled):hover{filter:brightness(1.09)}
.st-key-hh_generate_order button:not(:disabled):active{
    animation:none!important;transform:translateY(6px);
    box-shadow:inset 0 2px 2px rgba(255,255,255,.8),0 2px 0 #086500,0 4px 5px rgba(0,0,0,.18)!important
}
.st-key-hh_generate_order button:focus-visible{outline:3px solid #174d00;outline-offset:4px}
.st-key-hh_generate_order button:disabled{animation:none;opacity:.65;cursor:not-allowed}
@media(prefers-reduced-motion:reduce){
    .st-key-hh_generate_order button{animation:none!important;transition:none!important}
}
</style>''',unsafe_allow_html=True)
def config(k,default=None):
    try:return st.secrets.get(k,default)
    except Exception:return default
DEMO=os.getenv('HH_DEMO')=='1'
DB=config('database_url') or os.getenv('DATABASE_URL')
if not DB and DEMO:DB='sqlite:///demo.db'
if not DB:st.error('Aplicación aún no configurada. El administrador debe conectar la base de datos.');st.stop()
if not DEMO and not str(DB).startswith(('postgres://','postgresql://','postgresql+psycopg://')):st.error('Se requiere PostgreSQL persistente para producción.');st.stop()
@st.cache_resource
def store_for(url,core_version):return Store(url)
try:
    from pathlib import Path
    core_version=hashlib.sha256(Path(__file__).with_name('core.py').read_bytes()).hexdigest()
    store=store_for(DB,core_version)
except Exception:st.error('No se pudo conectar con la base de datos. Contacta al administrador.');st.stop()
if DEMO:
    st.warning('MODO DEMOSTRACIÓN. No introducir datos reales ni realizar pagos.')
    if not store.catalog(True):
        for p in [('018-LAV','LAVASECADORAS','LAVA-SECADORA SAMSUNG 18 KG/11 KG (2 en 1)','WD18DB8995BZT2','18/11 Kg | Inverter',18600,9800),('012-TV','TELEVISORES','SMART TV LG 55” UHD 4K','EJEMPLO-TV','55 pulgadas | UHD',6000,4200),('025-REF','REFRIGERADORES','REFRIGERADOR MABE 370 L','EJEMPLO-REF','370 L | No Frost',5600,3900)]:store.save_product(dict(zip(['code','category','name','model','description','normal','offer'],p)))
logo=get_asset(store,'logo');qr=get_asset(store,'qr')
if logo:st.image(logo,width=220)
else:st.markdown('### HIPER HOUSE')
st.markdown('<div class="hh-brand-info"><div>IMPORTADORA Y DISTRIBUIDORA DE EQUIPOS PARA EL HOGAR - HIPERHOUSE SRL | Nit 300 948 027</div><div>📍 ORURO: Calle Bolivar #390 - Entre Av. Brasil y Rajka Bakovic &nbsp;|&nbsp; ☎ 78096999 | 62409595</div></div>',unsafe_allow_html=True)
def title(s):
    style='hh-title hh-title-purchase' if s=='SOLICITUD DE COMPRA' else 'hh-title'
    st.markdown(f'<div class="{style}">{html.escape(s)}</div>',unsafe_allow_html=True)
def status(o):
    s=o['status']; color='#a87900' if s==STATES[0] else '#d02020' if s in STATES[4:] else '#138939'
    val=html.escape(s)
    if s==STATES[1]:val='PAGADO <span style="color:#ef710c">| EN PROCESO DE ENVIO</span>'
    st.markdown(f'<div style="font-weight:800;color:{color};font-size:1.1rem">{val}</div>',unsafe_allow_html=True)
    if s==STATES[0] and o.get('receipt'):st.info('Comprobante recibido. Pendiente de verificación por HIPER HOUSE.')

def user_fields(prefix,old=None):
    old=old or {}; d={}
    st.subheader('DATOS DEL CLIENTE')
    for k,l in [('nombre','1. NOMBRES Y APELLIDOS: *'),('ci','2. CARNET DE IDENTIDAD: *'),('celular','3. NUMERO DE CELULAR/WHATSAPP: *'),('ciudad','4. CIUDAD: *')]:d[k]=st.text_input(l,value=old.get(k,''),key=prefix+k,max_chars=150,placeholder='OBLIGATORIO')
    st.subheader('DATOS PARA LA FACTURA')
    for k,l in [('razon','5. RAZON SOCIAL o NOMBRE:'),('nit','6. NIT:')]:d[k]=st.text_input(l,value=old.get(k,''),key=prefix+k,max_chars=150,placeholder='OPCIONAL')
    st.markdown('<h3>INFORMACION PARA EL ENVIO <strong style="font-weight:900;text-decoration:underline;text-underline-offset:3px">GRATUITO</strong></h3>', unsafe_allow_html=True)
    labels={
        DELIVERY[0]:DELIVERY[0],
        DELIVERY[1]:DELIVERY[1]+' (El Cliente recoge en la Transportadora)  \n:red[Tiempo de Entrega hasta 24 Horas]',
        DELIVERY[2]:DELIVERY[2]+' (La Transportadora le entrega en su domicilio)  \n:red[Tiempo de Entrega hasta 24 - 48 Horas]'
    }
    d['modalidad']=st.radio('Seleccione una modalidad *',DELIVERY,index=DELIVERY.index(old['modalidad']) if old.get('modalidad') in DELIVERY else None,format_func=lambda x:labels[x],key=prefix+'modalidad') or ''
    d['destino']=''; d['direccion']=''
    if d['modalidad'] in (DELIVERY[1],DELIVERY[2]):
        d['destino']=st.text_input('7. CIUDAD DEL ENVIO: *',value=old.get('destino',''),key=prefix+'destino',max_chars=150,placeholder='OBLIGATORIO')
        address_label='8. DIRECCION DE ENTREGA: *' if d['modalidad']==DELIVERY[2] else '8. DIRECCION DE ENTREGA: (OPCIONAL)'
        d['direccion']=st.text_area(address_label,value=old.get('direccion',''),key=prefix+'direccion',max_chars=500,placeholder='OBLIGATORIO' if d['modalidad']==DELIVERY[2] else 'OPCIONAL')
    return d

def product_img(photo):
    if photo.startswith('data:image/png;base64,'):
        try:st.image(base64.b64decode(photo.split(',',1)[1]),width=78)
        except Exception:pass
    elif photo.startswith('https://'):st.image(photo,width=78)
    else:st.caption('SIN FOTO')

def cart_ui(prefix,initial=None,original=None):
    key=prefix+'cart'
    if key not in st.session_state:st.session_state[key]=dict(initial or {})
    cart=st.session_state[key]; ps=store.catalog(); by={p['code']:p for p in ps}; old=initial or {}; cats=sorted({p['category'] for p in ps})
    is_purchase=prefix=='new'
    if is_purchase:
        # Natural ascending product-code order, independent of registration date or name.
        def product_code_key(p):
            code=p['code'].strip().casefold()
            parts=re.split(r'(\d+)',code)
            return (tuple((0,int(part)) if part.isdigit() else (1,part) for part in parts),code)
        ps=sorted(ps,key=product_code_key)
    reviewing=is_purchase and bool(st.session_state.get(prefix+'review_cart',False)) and bool(cart)
    if not reviewing:
        st.subheader('SELECCIONA TUS PRODUCTOS')
        cat=st.selectbox('Categoría', ['— Seleccionar categoría —']+cats,key=prefix+'cat')
    else:
        cat='— Seleccionar categoría —'
    if cat in cats:
        search=st.text_input('Buscar por modelo, nombre o código',key=prefix+'search').lower().strip()
        for p in [p for p in ps if p['category']==cat and (not search or search in ' '.join([p['name'],p['model'],p['code']]).lower())]:
            with st.container(border=True):
                a,b=st.columns([1,4]);
                with a:product_img(p['photo'])
                with b:
                    st.markdown(f'<div class="hh-name">{html.escape(p["name"])}</div><div class="hh-small">{html.escape(p["description"])}<br><span style="color:#d00000">Modelo: #{html.escape(p["model"])}<br>Cod. Producto: {html.escape(p["code"])}</span></div><span class="hh-normal">{money(p["normal"])}</span><span class="hh-offer">{money(p["offer"])}</span>',unsafe_allow_html=True)
                    if not p['available']:st.markdown('<span class="hh-sold">AGOTADO</span>',unsafe_allow_html=True)
                    else:
                        customer_form=prefix=='new' or prefix.startswith('cli')
                        action_key='hh_customer_product_actions_'+hashlib.sha256((prefix+'|'+p['code']).encode()).hexdigest()[:24] if customer_form else None
                        with st.container(key=action_key):
                            q=st.number_input('CANTIDAD' if customer_form else 'Cantidad',min_value=1,max_value=10000,value=1,step=1,key=prefix+'q'+p['code'])
                            if st.button('AGREGAR AL CARRITO',key=prefix+'add'+p['code'],use_container_width=True):
                                cart[p['code']]=min(10000,cart.get(p['code'],0)+q)
                                st.session_state[prefix+'cartqty'+p['code']]=cart[p['code']]
                                if is_purchase:st.session_state[prefix+'added_product']=p['name']
                                st.rerun()
        if not is_purchase:
            def close():st.session_state[prefix+'cat']='— Seleccionar categoría —'
            st.button('FINALIZAR SELECCIÓN DE CATEGORÍA',key=prefix+'close',on_click=close,use_container_width=True)
    if is_purchase:
        added=st.session_state.pop(prefix+'added_product',None)
        if added:
            st.success('¡PRODUCTO AGREGADO CON ÉXITO! '+added+'. Puedes continuar comprando en esta u otras categorías.')
        units=sum(int(st.session_state.get(prefix+'cartqty'+code,qty)) for code,qty in cart.items())
        if cart:
            st.markdown('**🛒 Ya tienes '+str(units)+(' producto' if units==1 else ' productos')+' en tu carrito.**')
        def continue_shopping():
            st.session_state[prefix+'review_cart']=False
            st.session_state[prefix+'cat']='— Seleccionar categoría —'
            st.session_state.pop(prefix+'search',None)
        def review_cart():
            st.session_state[prefix+'review_cart']=True
            st.session_state[prefix+'cat']='— Seleccionar categoría —'
            st.session_state.pop(prefix+'search',None)
        if cat in cats or cart:
            with st.container(key='hh_finalize_category_btn'):
                st.markdown('<div class="hh-purchase-choice-hint">SI DESEAS COMPRAR OTRO PRODUCTO DE OTRA CATEGORIA, PRESIONA AQUI:</div>',unsafe_allow_html=True)
                st.button('SEGUIR COMPRANDO',key=prefix+'close',on_click=continue_shopping,use_container_width=True)
            if not reviewing:
                with st.container(key='hh_review_cart_btn'):
                    st.markdown('<div class="hh-purchase-choice-hint">SI YA ESCOGISTE TODOS TUS PRODUCTOS PRESIONA AQUI:</div>',unsafe_allow_html=True)
                    st.button('REVISAR PRODUCTOS Y CONCRETAR COMPRA',key=prefix+'review_button',on_click=review_cart,disabled=not cart,use_container_width=True)
        if reviewing:
            st.caption('Revisa las cantidades y el total de tu carrito. Cuando esté todo correcto, genera tu orden de compra con el botón verde de abajo.')
    st.subheader('MI CARRITO DE COMPRAS')
    if not cart:st.caption('Aún no has seleccionado productos.')
    for code in list(cart):
        p=(original or {}).get(code) or by.get(code) or {'name':code,'offer':0}; a,b,c=st.columns([4,2,1])
        a.write(p['name']);a.markdown(f'<div class="hh-small"><span style="color:#d00000">{html.escape(code)}</span> · <span style="color:#777">{money(p["offer"])}</span></div>',unsafe_allow_html=True)
        q=b.number_input('Cantidad',min_value=1,max_value=10000,value=int(cart[code]),key=prefix+'cartqty'+code,label_visibility='collapsed');cart[code]=q
        if c.button('✕',key=prefix+'rm'+code):
            cart.pop(code)
            st.session_state.pop(prefix+'cartqty'+code,None)
            if is_purchase and not cart:st.session_state[prefix+'review_cart']=False
            st.rerun()
    st.caption('ENVÍO GRATUITO · Bs. 0')
    st.markdown(f'### TOTAL A PAGAR: {money(sum(((original or {}).get(c) or by.get(c,{})).get("offer",0)*q for c,q in cart.items()))}')
    if initial:st.caption('Se conservan los precios originales de los productos existentes.')
    return dict(cart)

def docs(o):
    pdf=pdf_order(o,logo,qr,DEMO);png=png_order(pdf);return pdf,png

def side_effect(event,o):
    failures=[]
    for name,fn in [('Drive',lambda cfg:drive_backup(cfg,o,*docs(o))),('Correo',lambda cfg:notify(cfg,event,o)),('WhatsApp',lambda cfg:whatsapp(cfg,event,o))]:
        cfg=config({'Drive':'drive','Correo':'smtp','WhatsApp':'whatsapp'}[name])
        if cfg and not DEMO:
            try:fn(dict(cfg))
            except Exception:failures.append(name)
    if failures:st.session_state['notice']='Orden guardada en la base de datos. No se completó: '+', '.join(failures)+'. Revisa la configuración.'

def show_order(o,token=None,admin=False):
    if not admin:
        def fetch_current():
            return store.get(o['number'],token)
        def submit_receipt(up):
            store.receipt(o['number'],token,up.getvalue(),up.type,o['revision'])
            side_effect('Comprobante recibido',store.get(o['number'],token))
        pdf,png=docs(o)
        purchase_screen(o,pdf,png,header_image=get_asset(store,'confirmation_banner'),bank_qr=qr,fetch=fetch_current,submit=submit_receipt if not DEMO else None,demo=DEMO,shipping_banner=get_asset(store,'shipping_banner') if o['status'] in STATES[2:4] else None)
        base=str(config('public_url','')).rstrip('/')
        link=f'{base}/?orden={o["number"]}&acceso={token}' if base else f'?orden={o["number"]}&acceso={token}'
        st.info('Guarda este enlace privado para volver a consultar tu orden. No lo compartas con terceros.')
        st.code(link,language=None)
        if o['status']==STATES[0] and not o.get('receipt'):
            with st.expander('MODIFICAR ORDEN DE COMPRA'):
                edit_ui(o,token,False)
        return
    st.subheader(o['number']);status(o);st.caption('Fecha y hora de registro: '+local(o['created'])+' | Vence: '+local(o['expires'])+' | Versión: '+str(o['revision']))
    for i in o['items']:st.write(f"{i['qty']} × {i['name']} · {i['code']} · {money(i['subtotal'])}")
    st.markdown('### TOTAL: '+money(o['total']))
    pdf,png=docs(o)
    with st.expander('VER ORDEN DE COMPRA',expanded=True):
        st.download_button('1. DESCARGAR PDF',pdf,o['number']+'.pdf','application/pdf',key='pdf'+o['number'],use_container_width=True)
        st.download_button('2. DESCARGAR PNG',png,o['number']+'.png','image/png',key='png'+o['number'],use_container_width=True)
        st.image(png,use_container_width=True)

def edit_ui(o,token=None,admin=False):
    pre=('adm' if admin else 'cli')+o['number']+str(o['revision']);d=user_fields(pre,o['customer']);cart=cart_ui(pre,{i['code']:i['qty'] for i in o['items']},{i['code']:i for i in o['items']})
    if st.button('GUARDAR CAMBIOS',key=pre+'save',disabled=not cart):
        try:store.edit(o['number'],d,cart,o['revision'],token,admin);side_effect('Orden modificada',store.get(o['number'],token,admin));st.rerun()
        except (ValueError,PermissionError) as e:st.error(str(e))

def safe_cell(v):
    return "'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v

def workbook(rows,sheet):
    wb=Workbook();ws=wb.active;ws.title=sheet
    for r in rows:ws.append([safe_cell(v) for v in r])
    from openpyxl.styles import Font,PatternFill
    for c in ws[1]:c.font=Font(color='FFFFFF',bold=True);c.fill=PatternFill('solid',fgColor='202020')
    ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
    for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(55,max(14,max(len(str(c.value or '')) for c in col)+2))
    b=io.BytesIO();wb.save(b);return b.getvalue()

HEAD=['codigo','categoria','nombre','modelo','descripcion','precio_normal','precio_oferta','imagen_url','disponible','visible']
def products_admin():
    st.markdown('<div class="hh-title">PRODUCTOS E INVENTARIO</div>',unsafe_allow_html=True)
    ps=store.catalog(True);codes={p['code']:p for p in ps}
    c1,c2,c3=st.columns(3)
    c1.metric('Productos registrados',len(ps))
    c2.metric('Disponibles',sum(bool(p['available']) for p in ps))
    c3.metric('Agotados',sum(not p['available'] for p in ps))
    cats=sorted({p['category'] for p in ps})
    category=st.selectbox('Filtrar categoría',['TODAS']+cats,key='hh_product_filter_cat')
    availability=st.selectbox('Filtrar disponibilidad',['TODOS','DISPONIBLE','AGOTADO','OCULTO'],key='hh_product_filter_avail')
    search=st.text_input('Buscar producto por nombre, modelo o código',key='hh_product_search').strip().casefold()
    matched=[p for p in ps if (category=='TODAS' or p['category']==category) and
             (availability=='TODOS' or (availability=='DISPONIBLE' and p['available']) or (availability=='AGOTADO' and not p['available']) or (availability=='OCULTO' and not p['visible'])) and
             search in ' '.join([p['name'],p['model'],p['code']]).casefold()]
    if matched:
        st.dataframe([{'Código':p['code'],'Producto':p['name'],'Categoría':p['category'],'Modelo':p['model'],'Normal':money(p['normal']),'Oferta':money(p['offer']),'Disponibilidad':'DISPONIBLE' if p['available'] else 'AGOTADO','Catálogo':'VISIBLE' if p['visible'] else 'OCULTO','Foto':'SÍ' if p.get('photo') else 'NO'} for p in matched],hide_index=True,use_container_width=True)
    else:st.info('No hay productos que coincidan. Puedes registrar un producto nuevo.')
    st.divider()
    choice=st.selectbox('Selecciona un producto para editar o registrar uno nuevo',['— Nuevo producto —']+[p['code'] for p in matched],format_func=lambda x:x if x not in codes else x+' · '+codes[x]['name'],key='hh_product_choice')
    p=codes.get(choice,{})
    st.subheader('EDITAR PRODUCTO' if p else 'REGISTRAR PRODUCTO NUEVO')
    st.caption('Imagen recomendada: PNG de 800 × 800 px con fondo transparente. Se ajusta automáticamente sin deformar el producto.')
    photo=st.file_uploader('IMAGEN REFERENCIAL DEL PRODUCTO (máx. 10 MB)',type=['png','jpg','jpeg','webp'],key='hh_product_photo_'+choice)
    prepared=None;photo_error=False
    if photo:
        try:
            prepared=photo_data(photo.getvalue())
            raw=base64.b64decode(prepared.split(',',1)[1])
            st.image(raw,width=220,caption='Vista previa del PNG optimizado · 800 × 800 px · '+str(round(len(raw)/1024))+' KB')
        except ValueError as e:
            photo_error=True;st.error(str(e))
    elif p.get('photo'):
        st.caption('Imagen guardada (se conserva si no cargas otra).')
        product_img(p['photo'])
    with st.form('product'+choice):
        code=st.text_input('CÓDIGO DEL PRODUCTO',p.get('code',''),disabled=bool(p))
        cat=st.text_input('CATEGORÍA',p.get('category','') or (category if category!='TODAS' else ''))
        name=st.text_input('NOMBRE COMERCIAL',p.get('name',''))
        model=st.text_input('MODELO',p.get('model',''))
        desc=st.text_area('DESCRIPCIÓN CORTA',p.get('description',''))
        normal=st.number_input('PRECIO NORMAL (Bs)',min_value=0.0,value=p.get('normal',0)/100,step=1.0)
        offer=st.number_input('PRECIO DE OFERTA (Bs)',min_value=0.0,value=p.get('offer',0)/100,step=1.0)
        avail=st.checkbox('DISPONIBLE (desmarcar para AGOTADO)',bool(p.get('available',1)))
        visible=st.checkbox('Visible en catálogo',bool(p.get('visible',1)))
        go=st.form_submit_button('GUARDAR CAMBIOS' if p else 'GUARDAR PRODUCTO NUEVO',use_container_width=True,disabled=photo_error)
    if go:
        try:
            if not code.strip() or not cat.strip() or not name.strip() or not model.strip():raise ValueError('Completa código, categoría, nombre y modelo.')
            if not p and code.strip() in codes:raise ValueError('El código ya existe. Selecciona el producto para editarlo.')
            store.save_product(dict(code=code,category=cat.strip().upper(),name=name,model=model,description=desc,normal=normal,offer=offer,photo=prepared if prepared is not None else p.get('photo',''),available=avail,visible=visible),create_only=not bool(p))
            st.session_state['notice']='Producto guardado: '+code.strip()
            st.rerun()
        except ValueError as e:st.error(str(e))
    st.divider()
    st.subheader('IMPORTACIÓN DE PRODUCTOS')
    overwrite=st.checkbox('Permitir actualizar productos existentes por código al importar',value=False,key='hh_import_overwrite')
    st.caption('Por defecto, las importaciones no sobrescriben los códigos ya registrados. Revisa los archivos antes de importar.')
    st.download_button('DESCARGAR PLANTILLA EXCEL',workbook([HEAD],'Productos'),'plantilla_productos.xlsx')
    ex=st.file_uploader('Importar Excel (usar plantilla)',type=['xlsx'])
    if ex and st.button('IMPORTAR EXCEL'):
        try:
            ws=load_workbook(io.BytesIO(ex.getvalue()),read_only=True,data_only=True).active;it=ws.values;header=list(next(it)); assert header==HEAD,'Encabezados incorrectos.';count=0;errors=[]
            for n,row in enumerate(it,2):
                if not any(x is not None for x in row):continue
                try:
                    d=dict(zip(HEAD,row));old=codes.get(str(d['codigo']),{});flag=lambda v: str(v).strip().lower() not in ['0','false','no','agotado']
                    url=str(d['imagen_url'] or old.get('photo',''));assert not url or url.startswith(('https://','data:image/png;base64,')),'Imagen debe ser HTTPS.'
                    store.save_product(dict(code=d['codigo'],category=str(d['categoria']).upper(),name=d['nombre'],model=d['modelo'],description=d['descripcion'] or '',normal=d['precio_normal'],offer=d['precio_oferta'],photo=url,available=flag(d['disponible']),visible=flag(d['visible'])),create_only=not overwrite);count+=1
                except ValueError as e:errors.append(f'Fila {n}: {e}')
                except Exception:errors.append(f'Fila {n}: datos inválidos')
            st.success(f'{count} productos importados.');[st.warning(e) for e in errors]
        except Exception:st.error('No se pudo importar. Verifica la plantilla y los datos.')
    st.subheader('Importar desde biblioteca de fichas')
    st.caption('Carga los archivos ZIP originales HHFICHA_. Se importan datos y fotos sin alterar la biblioteca.')
    zs=st.file_uploader('Fichas editables ZIP',type=['zip'],accept_multiple_files=True);cat=st.text_input('Categoría para estas fichas')
    if st.button('IMPORTAR FICHAS',disabled=not zs or not cat):
        for z in zs:
            try:store.save_product(import_ficha(z.getvalue(),cat.upper()),create_only=not overwrite);st.success(z.name+' importado')
            except Exception:st.error(z.name+': no se pudo importar. Revisa los precios y campos.')

    cfg=config('catalog_drive')
    if cfg:
        st.subheader('Biblioteca de Google Drive (solo lectura)')
        if st.button('CONSULTAR FICHAS EN DRIVE'):
            try:st.session_state['hh_fichas']=list_fichas(dict(cfg))
            except Exception:st.error('No se pudo conectar a la biblioteca.')
        found=st.session_state.get('hh_fichas',[])
        if found:
            options={f['id']:f for f in found}
            chosen=st.multiselect('Seleccionar fichas',list(options),format_func=lambda fid:options[fid]['name']);group=st.text_input('Categoría de las fichas seleccionadas',key='drive_cat')
            if st.button('IMPORTAR SELECCIÓN DE DRIVE',disabled=not chosen or not group):
                for fid in chosen:
                    try:store.save_product(import_ficha(read_ficha(dict(cfg),fid),group.upper()),create_only=not overwrite);st.success(options[fid]['name']+' importado')
                    except Exception:st.error(options[fid]['name']+': error de importación.')

def logistics_admin(o):
    d=o.get('logistics') or {};n=o['number'];pickup=o['customer']['modalidad']==DELIVERY[0]
    with st.expander('DATOS LOGÍSTICOS DE LA ORDEN',expanded=True):
        st.caption(o['customer']['modalidad']+' · Fechas y horas de Bolivia')
        if o.get('guide') and not pickup:
            st.download_button('DESCARGAR GUÍA ACTUAL',o['guide'],'guia.'+{'application/pdf':'pdf','image/png':'png','image/jpeg':'jpg'}[o['guide_mime']],o['guide_mime'],key='admin_guide_'+n)
        with st.form('logistics_'+n+'_'+o['updated']):
            values={}
            if pickup:
                values['pickup_date']=st.text_input('Fecha estimada para el recojo',value=d.get('pickup_date',''),placeholder='DD/MM/AAAA')
                values['pickup_hours']=st.text_input('Horario disponible para el recojo',value=d.get('pickup_hours',''))
                up=None;remove=False
            else:
                values['carrier']=st.text_input('Nombre de la transportadora',value=d.get('carrier',''))
                values['tracking_number']=st.text_input('Número de guía',value=d.get('tracking_number',''))
                values['dispatched_at']=st.text_input('Fecha y hora de despacho',value=d.get('dispatched_at',''),placeholder='DD/MM/AAAA HH:MM')
                values['estimated_date']=st.text_input('Fecha estimada de entrega',value=d.get('estimated_date',''),placeholder='DD/MM/AAAA')
                up=st.file_uploader('Cargar guía de transporte (máx. 10 MB)',type=['jpg','jpeg','png','pdf'])
                remove=st.checkbox('Retirar guía actual',disabled=not o.get('guide'))
            if o['status']==STATES[3]:
                values['delivered_at']=st.text_input('Fecha y hora de entrega real',value=d.get('delivered_at',''),placeholder='DD/MM/AAAA HH:MM')
            values['customer_note']=st.text_area('OBSERVACIONES PARA EL CLIENTE',value=d.get('customer_note',''),max_chars=1500)
            values['internal_note']=st.text_area('OBSERVACIONES INTERNAS (PRIVADAS)',value=d.get('internal_note',''),max_chars=1500)
            saved=st.form_submit_button('GUARDAR DATOS LOGÍSTICOS',use_container_width=True)
        if saved:
            try:
                if up and remove:raise ValueError('Selecciona reemplazar o retirar la guía, no ambos.')
                store.save_logistics(n,values,guide=up.getvalue() if up else None,mime=up.type if up else None,remove=remove,expected_updated=o['updated'])
                st.session_state['notice']='Datos logísticos guardados.'
                st.rerun()
            except ValueError as e:st.error(str(e))

def orders_admin():
    if st.session_state.pop('hh_order_deleted',False):
        st.session_state.pop('hh_orders_selection_real',None)
    n=orders_list(store)
    if not n:return
    o=store.get(n,admin=True);s=o['status']
    prefix='hh_ord_'+n+'_'+str(o['revision'])+'_'
    st.divider()
    st.subheader('DETALLE DE LA ORDEN')
    d=o['customer']
    with st.expander('DATOS DEL CLIENTE Y ENTREGA',expanded=True):
        for k,label in [('nombre','Cliente'),('ci','Carnet'),('celular','Celular'),('ciudad','Ciudad'),('razon','Razón social'),('nit','NIT'),('modalidad','Modalidad'),('destino','Destino'),('direccion','Dirección')]:
            if d.get(k):st.text(label+': '+str(d[k]))
    show_order(o,admin=True)
    if o.get('receipt'):
        with st.expander('COMPROBANTE DE PAGO RECIBIDO',expanded=s==STATES[0]):
            st.caption('Comprobante recibido para versión '+str(o['receipt_revision']))
            if o['receipt_mime'] in ('image/png','image/jpeg'):
                try:st.image(o['receipt'],use_container_width=True)
                except Exception:st.caption('No se pudo visualizar la imagen. Descarga el archivo para revisarlo.')
            st.download_button('DESCARGAR COMPROBANTE RECIBIDO',o['receipt'],'comprobante.'+{'application/pdf':'pdf','image/png':'png','image/jpeg':'jpg'}[o['receipt_mime']],o['receipt_mime'],key=prefix+'receipt')
    if s in [STATES[0],STATES[4]]:
        hours=st.number_input('Horas adicionales',min_value=0.25,max_value=8760.0,value=2.0,step=0.25,key=prefix+'hours')
        if st.button('AMPLIAR / REACTIVAR',key=prefix+'extend'):
            try:store.extend(n,hours);side_effect('Validez ampliada',store.get(n,admin=True));st.rerun()
            except ValueError as e:st.error(str(e))
    if s==STATES[0]:payment_controls(o,store,side_effect,prefix+'payment_'+o['updated']+'_',allow_without_receipt=True)
    if s in STATES[1:4]:logistics_admin(o)
    if s==STATES[1]:
        st.write('Diferencia por conciliar: '+money(o['total']-o['paid']))
        pay=st.number_input('Importe total recibido tras conciliación',min_value=0.0,value=o['paid']/100,key=prefix+'reconcile_amount');note=st.text_input('Motivo / pago adicional / devolución',key=prefix+'reconcile_note')
        if st.button('REGISTRAR CONCILIACIÓN',disabled=not note,key=prefix+'reconcile'):store.reconcile(n,cents(pay),note);st.rerun()
    if s in STATES[1:3]:shipping_controls(o,store,side_effect,prefix+'shipping_'+o['updated']+'_')
    if s in [STATES[0],STATES[1],STATES[4]]:
        with st.expander('MODIFICAR ORDEN'):edit_ui(o,admin=True)
        with st.expander('ANULAR ORDEN'):
            note=st.text_input('Motivo de anulación y devolución si corresponde',key=prefix+'cancel_note');confirm=st.checkbox('Confirmo la anulación',key=prefix+'cancel_confirmation')
            if st.button('ANULAR',disabled=not note or not confirm,key=prefix+'cancel'):store.transition(n,STATES[5],note=note);side_effect('Orden anulada',store.get(n,admin=True));st.rerun()
    if config('drive') and st.button('REINTENTAR RESPALDO DRIVE',key=prefix+'backup'):
        try:drive_backup(dict(config('drive')),o,*docs(o));st.success('Respaldo enviado a Drive.')
        except Exception:st.error('No se pudo guardar en Drive.')
    with st.expander('HISTORIAL'):
        for e in store.events(n):st.write(local(e['time'])+' | '+e['actor']+' | '+e['event'])
    with st.expander('ELIMINAR ORDEN DE PRUEBA'):
        st.warning('Eliminación irreversible del registro y su historial. Solo para simulacros sin pagos reales ni obligaciones pendientes. No se devuelve dinero ni se eliminan copias externas.')
        st.text('Orden seleccionada: '+n)
        st.caption('Estado: '+s+' | Importe registrado como pagado: '+money(o['paid']))
        with st.form(prefix+'delete_test_'+o['updated']):
            confirm=st.checkbox('Confirmo que esta orden fue exclusivamente una prueba y que no hay pagos reales ni obligaciones pendientes.')
            typed=st.text_input('Escribe el número exacto de la orden: '+n)
            password=st.text_input('Confirma tu contraseña de administrador',type='password')
            remove=st.form_submit_button('ELIMINAR DEFINITIVAMENTE ORDEN DE PRUEBA',use_container_width=True)
        if remove:
            if not confirm or typed.strip()!=n:
                st.error('Debes confirmar que es una prueba y escribir el número exacto.')
            else:
                try:
                    salt,expected_hash=str(config('admin_password_hash') or '').split(chr(36))
                    actual=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
                    authorized=hmac.compare_digest(actual,expected_hash)
                except Exception:authorized=False
                if DEMO and password=='demo':authorized=True
                if not st.session_state.get('admin') or not authorized:
                    st.error('No se pudo verificar la autorización. No se eliminó ningún registro.')
                else:
                    try:
                        store.delete_test_order(n,typed,o['updated'],confirmed=confirm)
                        st.session_state['hh_order_deleted']=True
                        st.session_state['notice']='Orden de prueba eliminada: '+n
                        st.rerun()
                    except (ValueError,PermissionError) as e:st.error(str(e))
                    except Exception:st.error('No se pudo completar la eliminación. Revisa el registro antes de reintentar.')


def order_preview_admin(confirmation=False,tracking=False):
    from datetime import timedelta
    from core import now, stamp
    st.subheader('VISTA DE PRUEBA — SEGUIMIENTO DE LA COMPRA' if tracking else 'VISTA DE PRUEBA — CONFIRMACIÓN DE COMPRA' if confirmation else 'VISTA DE PRUEBA — ORDEN DE COMPRA')
    st.info('Solo para revisar el diseño. No crea órdenes, no modifica productos ni consume números correlativos. El QR real no se incluye.')
    if tracking:
        mode=st.radio('Modalidad de entrega para la prueba',DELIVERY,index=1,key='preview_tracking_delivery_v2')
    else:
        mode=st.radio('Modalidad de entrega para la prueba',DELIVERY,key='preview_delivery')
    if confirmation:
        if st.button('REINICIAR CONTADOR DE PRUEBA',key='reset_confirmation_demo'):
            st.session_state.pop('confirmation_demo_created',None)
            st.session_state.pop('confirmation_demo_receipt',None)
            st.session_state.pop('hh_open_receipt_OC-DEMO-0000',None)
            st.session_state.pop('hh_receipt_wa_open_OC-DEMO-0000',None)
        if 'confirmation_demo_created' not in st.session_state:
            st.session_state['confirmation_demo_created']=now()
        t=st.session_state['confirmation_demo_created']
    else:
        t=now()
    items=[
        dict(name='LAVASECADORA SAMSUNG 11 KG / 7 KG',category='Línea Blanca',model='MODELO-EJEMPLO-SAM',code='DEMO-LAV',description='Lavado y secado',qty=1,offer=689000,subtotal=689000),
        dict(name='TELEVISOR LG 55” 4K UHD SMART TV',category='Televisores',model='MODELO-EJEMPLO-LG',code='DEMO-TV',description='Smart TV UHD 4K',qty=1,offer=425000,subtotal=425000),
        dict(name='REFRIGERADOR MABE 300 L',category='Refrigeración',model='MODELO-EJEMPLO-MABE',code='DEMO-REF',description='No Frost',qty=1,offer=539000,subtotal=539000),
    ]
    real_catalog_preview=False
    if not confirmation and not tracking:
        from product_images import order_photo
        source=st.radio('Productos de la orden de prueba',['PRODUCTOS REALES DEL CATÁLOGO','PRODUCTOS FICTICIOS'],key='preview_order_source_v2')
        if source=='PRODUCTOS REALES DEL CATÁLOGO':
            real_catalog_preview=True
            ps=[p for p in store.catalog() if p['available']]
            if not ps:
                st.info('No hay productos visibles y disponibles. Selecciona productos ficticios para continuar.')
                return
            by={p['code']:p for p in ps}
            selected=st.multiselect('Selecciona productos para la orden de prueba',list(by),default=list(by)[:3],format_func=lambda code:code+' · '+by[code]['name'],key='preview_real_products_v2')
            if not selected:
                st.info('Selecciona al menos un producto para visualizar la orden.')
                return
            items=[]
            for code in selected:
                p=by[code]
                qty=st.number_input('Cantidad · '+p['name'],min_value=1,max_value=100,value=1,step=1,key='preview_real_qty_'+code)
                items.append(dict(code=code,name=p['name'],model=p['model'],category=p['category'],description=p['description'],offer=p['offer'],photo=order_photo(p['photo']),qty=qty,subtotal=p['offer']*qty))
            st.caption('Se usan las imágenes y precios de oferta actuales del catálogo. No se registra ninguna venta.')
    customer=dict(nombre='CLIENTE DE PRUEBA',ci='0000000',celular='70000000',ciudad='Oruro',razon='CLIENTE DE PRUEBA',nit='0000000',modalidad=mode,destino='Cochabamba' if mode!=DELIVERY[0] else '',direccion='Av. Ejemplo #123' if mode==DELIVERY[2] else '')
    o=dict(number='OC-DEMO-0000',status=STATES[0],created=stamp(t),expires=stamp(t+timedelta(hours=2)),revision=1,customer=customer,items=items,total=sum(i['subtotal'] for i in items),paid=0)
    if real_catalog_preview:o['real_catalog_preview']=True
    if confirmation:
        if st.session_state.get('confirmation_demo_receipt',False):
            o['receipt']=True
            if st.button('VOLVER A PAGO PENDIENTE',key='preview_receipt_back'):
                st.session_state.pop('confirmation_demo_receipt',None)
                st.session_state.pop('hh_receipt_wa_open_OC-DEMO-0000',None)
                st.rerun()
        elif st.button('VER CONFIRMACIÓN DE COMPROBANTE DE PRUEBA',key='preview_receipt_direct'):
            st.session_state['confirmation_demo_receipt']=True
            st.rerun()
    if tracking:
        choices=STATES[1:4]
        if mode==DELIVERY[0]:
            labels=['PAGADO | EN PREPARACIÓN PARA RECOJO','PAGADO | LISTO PARA RECOGER','ENTREGADO AL CLIENTE']
        else:
            labels=choices
        o['status']=st.radio('Estado de seguimiento de prueba',choices,index=1,format_func=lambda v:labels[choices.index(v)],key='preview_tracking_status_v2')
        o['paid']=o['total']
        o['receipt']=True
        if mode==DELIVERY[0]:
            o['logistics']=dict(pickup_date='02/12/2026',pickup_hours='09:00 a 18:00 (ejemplo)',customer_note='Presenta tu número de orden al recoger tus productos.')
        else:
            o['logistics']=dict(carrier='TRANSPORTADORA DE PRUEBA',tracking_number='00012345',dispatched_at='01/12/2026 15:30' if o['status']!=STATES[1] else '',estimated_date='02/12/2026',customer_note='Datos ficticios para la vista de prueba.')
        if o['status']==STATES[3]:o['logistics']['delivered_at']='02/12/2026 12:00'
        purchase_screen(o,None,None,demo=True,shipping_banner=get_asset(store,'shipping_banner'))
        return
    pdf=pdf_order(o,logo=logo,qr=None,demo=True)
    png=png_order(pdf)
    if confirmation:
        purchase_screen(o,pdf,png,header_image=get_asset(store,'confirmation_banner'),demo=True)
        return
    st.download_button('1. DESCARGAR ORDEN DE PRUEBA PDF',pdf,'orden_de_prueba.pdf','application/pdf',key='preview_pdf',use_container_width=True)
    st.download_button('2. DESCARGAR ORDEN DE PRUEBA PNG',png,'orden_de_prueba.png','image/png',key='preview_png',use_container_width=True)
    st.image(png,caption='Vista previa de la orden de compra de prueba',use_container_width=True)

def settings_admin():
    st.subheader('CONFIGURACIÓN CORPORATIVA')
    for k,l in [('logo','LOGO ORIGINAL'),('qr','QR BANCARIO DE MONTO ABIERTO'),('confirmation_banner','ENCABEZADO DE CONFIRMACIÓN DE COMPRA'),('shipping_banner','ENCABEZADO DE INFORMACIÓN DEL ENVÍO Y TRANSPORTADORA')]:
        cur=get_asset(store,k)
        if cur:
            if k in ('confirmation_banner','shipping_banner'):
                with Image.open(io.BytesIO(cur)) as im:st.image(im.copy(),use_container_width=True)
            else:st.image(cur,width=160)
        up=st.file_uploader(l,type=['png','jpg','jpeg','webp'] if k in ('confirmation_banner','shipping_banner') else ['png','jpg','jpeg'],key=k)
        if st.button('GUARDAR '+l,disabled=up is None):
            try:
                with Image.open(io.BytesIO(up.getvalue())) as im:im.verify()
                put_asset(store,k,up.getvalue());st.rerun()
            except Exception:st.error('Archivo inválido.')
    for k in ['drive','smtp','whatsapp','public_url']:st.write(k+': '+('Configurado' if config(k) else 'Pendiente de configurar'))

def login():
    if st.session_state.get('admin') and time.time()-st.session_state.get('admin_last',0)<1800:
        st.session_state['admin_last']=time.time();return True
    st.session_state.pop('admin',None)
    if time.time()<st.session_state.get('login_lock',0):st.warning('Demasiados intentos. Intenta más tarde.');return False
    expected=config('admin_password_hash') or ''
    with st.form('login'):
        u=st.text_input('Usuario');pw=st.text_input('Contraseña',type='password');go=st.form_submit_button('INGRESAR')
    if go:
        try:
            salt,digest=expected.split('$');actual=hashlib.pbkdf2_hmac('sha256',pw.encode(),bytes.fromhex(salt),600000).hex();ok=hmac.compare_digest(actual,digest) and hmac.compare_digest(u,str(config('admin_user','admin')))
        except Exception:ok=False
        if DEMO and u=='demo' and pw=='demo':ok=True
        if ok:st.session_state['admin']=True;st.session_state['admin_last']=time.time();st.session_state['login_fail']=0;st.rerun()
        else:
            st.session_state['login_fail']=st.session_state.get('login_fail',0)+1
            if st.session_state['login_fail']>=5:st.session_state['login_lock']=time.time()+300;st.session_state['login_fail']=0
            st.error('Acceso denegado.')
    return False

def go_orders(filter_value='TODOS'):
    if filter_value=='PAGO EN VERIFICACIÓN':
        st.session_state['hh_admin_section']='Verificación de pagos'
        st.session_state['hh_pay_demo']=False
        st.session_state['hh_pay_search']=''
        st.session_state['hh_pay_select']=''
        return
    if filter_value==STATES[1]:
        st.session_state['hh_admin_section']='Gestión de envíos'
        st.session_state['hh_shipping_demo']=False
        st.session_state['hh_shipping_group']=PREP
        st.session_state['hh_shipping_mode']='TODAS'
        st.session_state['hh_shipping_search']=''
        st.session_state['hh_shipping_select']=''
        return
    st.session_state['hh_admin_section']='Órdenes'
    st.session_state['hh_orders_filter']=filter_value
    st.session_state['hh_orders_search']=''
    st.session_state['hh_orders_period']='TODAS LAS FECHAS'
    st.session_state['hh_orders_demo']=False
    st.session_state['hh_orders_selection_real']=''

notice=st.session_state.pop('notice',None)
if notice:st.warning(notice)
n=st.query_params.get('orden');token=st.query_params.get('acceso')
if n and token:
    try:show_order(store.get(n,token),token)
    except PermissionError:st.error('Enlace inválido o no autorizado.')
    if st.button('NUEVA SOLICITUD'):
        for k in list(st.session_state):
            if k.startswith('new'):del st.session_state[k]
        st.query_params.clear();st.rerun()
else:
    mode=st.sidebar.radio('HIPER HOUSE',['SOLICITUD DE COMPRA','PANEL ADMINISTRATIVO'])
    if mode=='SOLICITUD DE COMPRA':
        title(mode);d=user_fields('new');cart=cart_ui('new')
        ready=(config('accept_orders',False) is True and bool(logo and qr and config('public_url'))) or DEMO
        if not ready:st.info('La tienda todavía está en configuración. No se reciben pedidos.')
        with st.container(key='hh_generate_order'):
            generate_order=st.button('**PRESIONA AQUI** PARA GENERAR TU ORDEN DE COMPRA',type='primary',disabled=not cart or not ready,use_container_width=True)
        if generate_order:
            try:
                n,token=store.create(d,cart);st.query_params.update(orden=n,acceso=token);side_effect('Nueva solicitud',store.get(n,token));st.session_state.pop('newcart',None);st.rerun()
            except ValueError as e:st.error(str(e))
    else:
        title(mode)
        if login():
            if st.sidebar.button('CERRAR SESIÓN'):st.session_state.pop('admin',None);st.rerun()
            section=st.sidebar.radio('Administración',['Resumen general','Órdenes','Verificación de pagos','Gestión de envíos','Productos','Configuración','Orden de prueba','Confirmación de prueba','Seguimiento de prueba'],key='hh_admin_section')
            if section=='Resumen general':dashboard(store,go_orders)
            elif section=='Órdenes':orders_admin()
            elif section=='Verificación de pagos':payments_admin(store,side_effect)
            elif section=='Gestión de envíos':shipping_admin(store,side_effect,logistics_admin)
            elif section=='Productos':products_admin()
            elif section=='Orden de prueba':order_preview_admin()
            elif section=='Confirmación de prueba':order_preview_admin(confirmation=True)
            elif section=='Seguimiento de prueba':order_preview_admin(tracking=True)
            else:settings_admin()
)
                    actual=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
                    authorized=hmac.compare_digest(actual,expected_hash)
                except Exception:authorized=False
                if DEMO and password=='demo':authorized=True
                if not st.session_state.get('admin') or not authorized:
                    st.error('No se pudo verificar la autorización. No se eliminó ningún registro.')
                else:
                    try:
                        store.delete_test_order(n,typed,o['updated'],confirmed=confirm)
                        st.session_state['hh_order_deleted']=True
                        st.session_state['notice']='Orden de prueba eliminada: '+n
                        st.rerun()
                    except (ValueError,PermissionError) as e:st.error(str(e))
                    except Exception:st.error('No se pudo completar la eliminación. Revisa el registro antes de reintentar.')


def order_preview_admin(confirmation=False,tracking=False):
    from datetime import timedelta
    from core import now, stamp
    st.subheader('VISTA DE PRUEBA — SEGUIMIENTO DE LA COMPRA' if tracking else 'VISTA DE PRUEBA — CONFIRMACIÓN DE COMPRA' if confirmation else 'VISTA DE PRUEBA — ORDEN DE COMPRA')
    st.info('Solo para revisar el diseño. No crea órdenes, no modifica productos ni consume números correlativos. El QR real no se incluye.')
    if tracking:
        mode=st.radio('Modalidad de entrega para la prueba',DELIVERY,index=1,key='preview_tracking_delivery_v2')
    else:
        mode=st.radio('Modalidad de entrega para la prueba',DELIVERY,key='preview_delivery')
    if confirmation:
        if st.button('REINICIAR CONTADOR DE PRUEBA',key='reset_confirmation_demo'):
            st.session_state.pop('confirmation_demo_created',None)
            st.session_state.pop('confirmation_demo_receipt',None)
            st.session_state.pop('hh_open_receipt_OC-DEMO-0000',None)
            st.session_state.pop('hh_receipt_wa_open_OC-DEMO-0000',None)
        if 'confirmation_demo_created' not in st.session_state:
            st.session_state['confirmation_demo_created']=now()
        t=st.session_state['confirmation_demo_created']
    else:
        t=now()
    items=[
        dict(name='LAVASECADORA SAMSUNG 11 KG / 7 KG',category='Línea Blanca',model='MODELO-EJEMPLO-SAM',code='DEMO-LAV',description='Lavado y secado',qty=1,offer=689000,subtotal=689000),
        dict(name='TELEVISOR LG 55” 4K UHD SMART TV',category='Televisores',model='MODELO-EJEMPLO-LG',code='DEMO-TV',description='Smart TV UHD 4K',qty=1,offer=425000,subtotal=425000),
        dict(name='REFRIGERADOR MABE 300 L',category='Refrigeración',model='MODELO-EJEMPLO-MABE',code='DEMO-REF',description='No Frost',qty=1,offer=539000,subtotal=539000),
    ]
    real_catalog_preview=False
    if not confirmation and not tracking:
        from product_images import order_photo
        source=st.radio('Productos de la orden de prueba',['PRODUCTOS REALES DEL CATÁLOGO','PRODUCTOS FICTICIOS'],key='preview_order_source_v2')
        if source=='PRODUCTOS REALES DEL CATÁLOGO':
            real_catalog_preview=True
            ps=[p for p in store.catalog() if p['available']]
            if not ps:
                st.info('No hay productos visibles y disponibles. Selecciona productos ficticios para continuar.')
                return
            by={p['code']:p for p in ps}
            selected=st.multiselect('Selecciona productos para la orden de prueba',list(by),default=list(by)[:3],format_func=lambda code:code+' · '+by[code]['name'],key='preview_real_products_v2')
            if not selected:
                st.info('Selecciona al menos un producto para visualizar la orden.')
                return
            items=[]
            for code in selected:
                p=by[code]
                qty=st.number_input('Cantidad · '+p['name'],min_value=1,max_value=100,value=1,step=1,key='preview_real_qty_'+code)
                items.append(dict(code=code,name=p['name'],model=p['model'],category=p['category'],description=p['description'],offer=p['offer'],photo=order_photo(p['photo']),qty=qty,subtotal=p['offer']*qty))
            st.caption('Se usan las imágenes y precios de oferta actuales del catálogo. No se registra ninguna venta.')
    customer=dict(nombre='CLIENTE DE PRUEBA',ci='0000000',celular='70000000',ciudad='Oruro',razon='CLIENTE DE PRUEBA',nit='0000000',modalidad=mode,destino='Cochabamba' if mode!=DELIVERY[0] else '',direccion='Av. Ejemplo #123' if mode==DELIVERY[2] else '')
    o=dict(number='OC-DEMO-0000',status=STATES[0],created=stamp(t),expires=stamp(t+timedelta(hours=2)),revision=1,customer=customer,items=items,total=sum(i['subtotal'] for i in items),paid=0)
    if real_catalog_preview:o['real_catalog_preview']=True
    if confirmation:
        if st.session_state.get('confirmation_demo_receipt',False):
            o['receipt']=True
            if st.button('VOLVER A PAGO PENDIENTE',key='preview_receipt_back'):
                st.session_state.pop('confirmation_demo_receipt',None)
                st.session_state.pop('hh_receipt_wa_open_OC-DEMO-0000',None)
                st.rerun()
        elif st.button('VER CONFIRMACIÓN DE COMPROBANTE DE PRUEBA',key='preview_receipt_direct'):
            st.session_state['confirmation_demo_receipt']=True
            st.rerun()
    if tracking:
        choices=STATES[1:4]
        if mode==DELIVERY[0]:
            labels=['PAGADO | EN PREPARACIÓN PARA RECOJO','PAGADO | LISTO PARA RECOGER','ENTREGADO AL CLIENTE']
        else:
            labels=choices
        o['status']=st.radio('Estado de seguimiento de prueba',choices,index=1,format_func=lambda v:labels[choices.index(v)],key='preview_tracking_status_v2')
        o['paid']=o['total']
        o['receipt']=True
        if mode==DELIVERY[0]:
            o['logistics']=dict(pickup_date='02/12/2026',pickup_hours='09:00 a 18:00 (ejemplo)',customer_note='Presenta tu número de orden al recoger tus productos.')
        else:
            o['logistics']=dict(carrier='TRANSPORTADORA DE PRUEBA',tracking_number='00012345',dispatched_at='01/12/2026 15:30' if o['status']!=STATES[1] else '',estimated_date='02/12/2026',customer_note='Datos ficticios para la vista de prueba.')
        if o['status']==STATES[3]:o['logistics']['delivered_at']='02/12/2026 12:00'
        purchase_screen(o,None,None,demo=True,shipping_banner=get_asset(store,'shipping_banner'))
        return
    pdf=pdf_order(o,logo=logo,qr=None,demo=True)
    png=png_order(pdf)
    if confirmation:
        purchase_screen(o,pdf,png,header_image=get_asset(store,'confirmation_banner'),demo=True)
        return
    st.download_button('1. DESCARGAR ORDEN DE PRUEBA PDF',pdf,'orden_de_prueba.pdf','application/pdf',key='preview_pdf',use_container_width=True)
    st.download_button('2. DESCARGAR ORDEN DE PRUEBA PNG',png,'orden_de_prueba.png','image/png',key='preview_png',use_container_width=True)
    st.image(png,caption='Vista previa de la orden de compra de prueba',use_container_width=True)

def settings_admin():
    st.subheader('CONFIGURACIÓN CORPORATIVA')
    for k,l in [('logo','LOGO ORIGINAL'),('qr','QR BANCARIO DE MONTO ABIERTO'),('confirmation_banner','ENCABEZADO DE CONFIRMACIÓN DE COMPRA'),('shipping_banner','ENCABEZADO DE INFORMACIÓN DEL ENVÍO Y TRANSPORTADORA')]:
        cur=get_asset(store,k)
        if cur:
            if k in ('confirmation_banner','shipping_banner'):
                with Image.open(io.BytesIO(cur)) as im:st.image(im.copy(),use_container_width=True)
            else:st.image(cur,width=160)
        up=st.file_uploader(l,type=['png','jpg','jpeg','webp'] if k in ('confirmation_banner','shipping_banner') else ['png','jpg','jpeg'],key=k)
        if st.button('GUARDAR '+l,disabled=up is None):
            try:
                with Image.open(io.BytesIO(up.getvalue())) as im:im.verify()
                put_asset(store,k,up.getvalue());st.rerun()
            except Exception:st.error('Archivo inválido.')
    for k in ['drive','smtp','whatsapp','public_url']:st.write(k+': '+('Configurado' if config(k) else 'Pendiente de configurar'))

def login():
    if st.session_state.get('admin') and time.time()-st.session_state.get('admin_last',0)<1800:
        st.session_state['admin_last']=time.time();return True
    st.session_state.pop('admin',None)
    if time.time()<st.session_state.get('login_lock',0):st.warning('Demasiados intentos. Intenta más tarde.');return False
    expected=config('admin_password_hash') or ''
    with st.form('login'):
        u=st.text_input('Usuario');pw=st.text_input('Contraseña',type='password');go=st.form_submit_button('INGRESAR')
    if go:
        try:
            salt,digest=expected.split('$');actual=hashlib.pbkdf2_hmac('sha256',pw.encode(),bytes.fromhex(salt),600000).hex();ok=hmac.compare_digest(actual,digest) and hmac.compare_digest(u,str(config('admin_user','admin')))
        except Exception:ok=False
        if DEMO and u=='demo' and pw=='demo':ok=True
        if ok:st.session_state['admin']=True;st.session_state['admin_last']=time.time();st.session_state['login_fail']=0;st.rerun()
        else:
            st.session_state['login_fail']=st.session_state.get('login_fail',0)+1
            if st.session_state['login_fail']>=5:st.session_state['login_lock']=time.time()+300;st.session_state['login_fail']=0
            st.error('Acceso denegado.')
    return False

def go_orders(filter_value='TODOS'):
    if filter_value=='PAGO EN VERIFICACIÓN':
        st.session_state['hh_admin_section']='Verificación de pagos'
        st.session_state['hh_pay_demo']=False
        st.session_state['hh_pay_search']=''
        st.session_state['hh_pay_select']=''
        return
    if filter_value==STATES[1]:
        st.session_state['hh_admin_section']='Gestión de envíos'
        st.session_state['hh_shipping_demo']=False
        st.session_state['hh_shipping_group']=PREP
        st.session_state['hh_shipping_mode']='TODAS'
        st.session_state['hh_shipping_search']=''
        st.session_state['hh_shipping_select']=''
        return
    st.session_state['hh_admin_section']='Órdenes'
    st.session_state['hh_orders_filter']=filter_value
    st.session_state['hh_orders_search']=''
    st.session_state['hh_orders_period']='TODAS LAS FECHAS'
    st.session_state['hh_orders_demo']=False
    st.session_state['hh_orders_selection_real']=''

notice=st.session_state.pop('notice',None)
if notice:st.warning(notice)
n=st.query_params.get('orden');token=st.query_params.get('acceso')
if n and token:
    try:show_order(store.get(n,token),token)
    except PermissionError:st.error('Enlace inválido o no autorizado.')
    if st.button('NUEVA SOLICITUD'):
        for k in list(st.session_state):
            if k.startswith('new'):del st.session_state[k]
        st.query_params.clear();st.rerun()
else:
    mode=st.sidebar.radio('HIPER HOUSE',['SOLICITUD DE COMPRA','PANEL ADMINISTRATIVO'])
    if mode=='SOLICITUD DE COMPRA':
        title(mode);d=user_fields('new');cart=cart_ui('new')
        ready=(config('accept_orders',False) is True and bool(logo and qr and config('public_url'))) or DEMO
        if not ready:st.info('La tienda todavía está en configuración. No se reciben pedidos.')
        with st.container(key='hh_generate_order'):
            generate_order=st.button('**PRESIONA AQUI** PARA GENERAR TU ORDEN DE COMPRA',type='primary',disabled=not cart or not ready,use_container_width=True)
        if generate_order:
            try:
                n,token=store.create(d,cart);st.query_params.update(orden=n,acceso=token);side_effect('Nueva solicitud',store.get(n,token));st.session_state.pop('newcart',None);st.rerun()
            except ValueError as e:st.error(str(e))
    else:
        title(mode)
        if login():
            if st.sidebar.button('CERRAR SESIÓN'):st.session_state.pop('admin',None);st.rerun()
            section=st.sidebar.radio('Administración',['Resumen general','Órdenes','Verificación de pagos','Gestión de envíos','Productos','Configuración','Orden de prueba','Confirmación de prueba','Seguimiento de prueba'],key='hh_admin_section')
            if section=='Resumen general':dashboard(store,go_orders)
            elif section=='Órdenes':orders_admin()
            elif section=='Verificación de pagos':payments_admin(store,side_effect)
            elif section=='Gestión de envíos':shipping_admin(store,side_effect,logistics_admin)
            elif section=='Productos':products_admin()
            elif section=='Orden de prueba':order_preview_admin()
            elif section=='Confirmación de prueba':order_preview_admin(confirmation=True)
            elif section=='Seguimiento de prueba':order_preview_admin(tracking=True)
            else:settings_admin()
