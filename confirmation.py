import html, time, math, io
from urllib.parse import quote
from datetime import datetime, timezone
from PIL import Image
import streamlit as st
from core import STATES, RESERVED, RESERVATION_EXPIRED, RESERVATIONS, DELIVERY, money, local

STYLE = """
<style>
.hh-confirmation{font-family:Inter,Arial,sans-serif;background:#fff;color:#242424;border:3px solid #ff8a00;border-radius:22px;box-shadow:0 5px 0 #dc4900,inset 0 2px 4px #ffe59d;padding:10px 10px 12px;text-align:center;margin:2px 0 6px}
.hh-confirm-number{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:.35rem .8rem;margin:0 0 5px}
.hh-confirm-number span{font-size:clamp(.82rem,2vw,1.05rem);font-weight:900}
.hh-confirm-number b{color:#ee5100;font-size:clamp(1.35rem,5vw,2.6rem);font-weight:900;overflow-wrap:anywhere}
.hh-state{margin:3px auto 10px;width:fit-content;max-width:100%;box-sizing:border-box;border-radius:36px;padding:.55rem 1.15rem;font-size:clamp(1.02rem,3.6vw,2.15rem);font-weight:900;line-height:1.13;color:#fff;text-shadow:0 2px 1px #733600;box-shadow:0 5px 0 #c43b00,0 9px 12px #0002,inset 0 2px 3px #fff9;border:2px solid #ffc300;background:linear-gradient(180deg,#ffe444,#ff9300 20%,#ff7100 54%,#f44700)}
.hh-state.hh-green{background:linear-gradient(#9bff57,#36d800 30%,#129700);border-color:#78f622;box-shadow:0 5px 0 #086600,0 9px 12px #0002;text-shadow:0 2px 1px #145400}
.hh-state.hh-red{background:linear-gradient(#ff8686,#e42323 35%,#b70000);border-color:#ff8585;box-shadow:0 5px 0 #880000,0 9px 12px #0002;text-shadow:0 2px 1px #660000}
.hh-confirm-label{font-size:clamp(.9rem,2.4vw,1.25rem);font-weight:800;margin-top:5px}
.hh-clock{color:#d00000;font-size:clamp(2.15rem,8vw,4.5rem);font-weight:900;line-height:1.15;letter-spacing:-.025em;font-variant-numeric:tabular-nums;padding:.2rem 0}
.hh-clock:before,.hh-clock:after{content:'›';display:inline-block;color:#f98600;font-size:.65em;vertical-align:.14em;margin:0 .16em}
.hh-clock:after{content:'‹'}
.hh-confirm-note{font-size:clamp(.78rem,2vw,1rem);font-weight:800;font-style:italic;line-height:1.35;border-top:1px solid #ffe4b6;padding-top:9px}
.hh-pay-title{font-family:Inter,Arial,sans-serif;text-align:center;font-size:clamp(1.35rem,4vw,2.1rem);font-weight:900;line-height:1.15;color:#111;margin:5px 0 7px}
.hh-pay-total{font-family:Inter,Arial,sans-serif;width:fit-content;max-width:100%;box-sizing:border-box;margin:0 auto 8px;padding:.45rem 1.3rem;border-radius:40px;background:linear-gradient(#ffe442,#ff9900 22%,#ff6600 57%,#ef3400);border:3px solid #ffc300;box-shadow:0 6px 0 #ba2600,0 9px 10px #0002,inset 0 2px 4px #fff9;color:white;font-size:clamp(1.7rem,6vw,3.6rem);font-weight:900;text-shadow:0 2px 2px #952800;text-align:center;overflow-wrap:anywhere}
.hh-success-fallback{border:3px solid #28c500;border-radius:18px;padding:1rem .5rem;text-align:center;color:#156d00;font-family:Inter,Arial,sans-serif;font-weight:900;font-size:clamp(1.05rem,3.5vw,1.65rem)}
.hh-demo-qr{height:145px;width:145px;margin:0 auto;border:1px solid #ccc;border-radius:12px;background:#f2f2f2;display:flex;align-items:center;justify-content:center;text-align:center;color:#555;font-weight:800}
.hh-pay-help{text-align:center;font-size:.95rem;color:#333}
.st-key-hh_confirm_pdf,.st-key-hh_confirm_png,.st-key-hh_confirm_upload{padding:2px 2px 7px}
.st-key-hh_confirm_pdf button,.st-key-hh_confirm_png button,.st-key-hh_confirm_upload button{
    --hh-depth:#bc3300;--hh-glow:#ffca00;
    background:linear-gradient(180deg,#ffe448 0%,#ff9c00 18%,#ff7000 55%,#ef3900 100%)!important;
    color:#fff!important;border:2px solid var(--hh-glow)!important;border-radius:19px!important;
    box-shadow:inset 0 2px 3px #fff9,0 6px 0 var(--hh-depth),0 10px 12px #0003;
    padding:.65rem .8rem;min-height:3.7rem;width:100%;white-space:normal!important;
    transition:filter .15s,transform .15s;animation:hh-confirm-press 2.5s ease-in-out infinite;
}
.st-key-hh_confirm_png button{--hh-depth:#a4a4a4;--hh-glow:#d2d2d2;background:linear-gradient(#fff,#f7f7f7 40%,#ddd)!important;color:#ef5000!important;animation-delay:.35s}
.st-key-hh_confirm_upload button{--hh-depth:#087000;--hh-glow:#a0ff38;background:linear-gradient(#b1ff5e,#4aeb00 23%,#21ca00 63%,#0e9700)!important;animation-delay:.7s}
.st-key-hh_confirm_pdf button p,.st-key-hh_confirm_png button p,.st-key-hh_confirm_upload button p{
    font-family:Inter,'Arial Black',Arial,sans-serif!important;font-weight:900!important;font-size:clamp(.9rem,2.7vw,1.16rem)!important;
    line-height:1.2!important;color:inherit!important;text-shadow:0 1px 2px #0005;white-space:normal!important;
}
.st-key-hh_confirm_png button p{text-shadow:0 1px 1px #ffb36a}
@keyframes hh-confirm-press{
    0%,64%,90%,100%{transform:translateY(0);box-shadow:inset 0 2px 3px #fff9,0 6px 0 var(--hh-depth),0 10px 12px #0003}
    76%{transform:translateY(4px);box-shadow:inset 0 2px 3px #fff9,0 2px 0 var(--hh-depth),0 5px 6px #0003}
}
.st-key-hh_confirm_pdf button:hover,.st-key-hh_confirm_png button:hover,.st-key-hh_confirm_upload button:hover{filter:brightness(1.08)}
.st-key-hh_confirm_pdf button:active,.st-key-hh_confirm_png button:active,.st-key-hh_confirm_upload button:active{animation:none!important;transform:translateY(5px)}
.st-key-hh_confirm_pdf button:disabled,.st-key-hh_confirm_png button:disabled,.st-key-hh_confirm_upload button:disabled{animation:none!important;opacity:.65}
@media(prefers-reduced-motion:reduce){
    .st-key-hh_confirm_pdf button,.st-key-hh_confirm_png button,.st-key-hh_confirm_upload button{animation:none!important;transition:none!important}
}

/* Compact layout only inside the confirmation screen. */
.st-key-hh_confirmation_screen[data-testid="stVerticalBlock"],
.st-key-hh_confirmation_screen > [data-testid="stVerticalBlock"]{gap:.65rem!important}
.st-key-hh_confirmation_screen [data-testid="stDivider"] hr{margin:.35rem 0!important}
.st-key-hh_confirm_pdf button p strong,.st-key-hh_confirm_png button p strong{
    display:block;font-weight:900!important;line-height:1.2!important
}
.st-key-hh_confirm_pdf button,.st-key-hh_confirm_png button{min-height:4.1rem;gap:.65rem;align-items:center}
.st-key-hh_confirm_pdf button [data-testid="stIconMaterial"],
.st-key-hh_confirm_png button [data-testid="stIconMaterial"],
.st-key-hh_confirm_upload button [data-testid="stIconMaterial"]{
    font-size:clamp(1.65rem,5vw,2.25rem)!important;
    width:auto!important;height:auto!important;line-height:1!important;flex-shrink:0!important
}
.st-key-hh_confirm_pdf button svg,.st-key-hh_confirm_png button svg,.st-key-hh_confirm_upload button svg{
    width:2rem!important;height:2rem!important;flex-shrink:0!important
}
.st-key-hh_confirm_pdf button [data-testid="stIconMaterial"],
.st-key-hh_confirm_png button [data-testid="stIconMaterial"]{
    border-right:1px solid currentColor;padding-right:.65rem
}
.st-key-hh_confirm_whatsapp a,.st-key-hh_confirm_whatsapp button{
    border:1px solid #148d47!important;border-radius:12px!important;background:linear-gradient(#29d86c,#159b50)!important;
    color:#fff!important;font-family:Inter,Arial,sans-serif!important;font-weight:800!important;
    min-height:2.7rem;box-shadow:0 3px 0 #0b7338
}
.st-key-hh_confirm_whatsapp a p,.st-key-hh_confirm_whatsapp button p{font-weight:800!important;color:#fff!important}
.st-key-hh_confirm_whatsapp a:hover{filter:brightness(1.07)}
.st-key-hh_confirm_whatsapp button:disabled{opacity:.7;cursor:not-allowed}

/* Receipt received: green framed confirmation, separate from verified payment. */
.st-key-hh_receipt_panel{background:#fff;border:3px solid #19bf00;border-radius:20px;padding:14px 12px 18px;box-shadow:0 3px 6px #0001;color:#222}
.hh-receipt-card{text-align:center;font-family:Inter,Arial,sans-serif;color:#222}
.hh-receipt-check{width:clamp(75px,16vw,125px);aspect-ratio:1;margin:0 auto 12px;border-radius:50%;background:radial-gradient(ellipse at 32% 20%,#c5ff50 0%,#5be900 23%,#1dc600 45%,#098600 75%,#075200 100%);border:4px solid #83ef16;box-shadow:inset 0 3px 5px #fff9,0 6px 0 #075800,0 10px 12px #0003;display:flex;align-items:center;justify-content:center}
.hh-receipt-check svg{width:72%;height:72%;filter:drop-shadow(0 3px 2px #003d0088)}
.hh-receipt-title{font-size:clamp(1.05rem,3.3vw,1.7rem);font-weight:900;line-height:1.22;color:#146300;margin:0 0 8px}
.hh-receipt-sub{font-size:clamp(.88rem,2.5vw,1.12rem);font-weight:650;line-height:1.4;margin-bottom:12px}
.hh-receipt-number{border-top:1px solid #ccc;padding-top:10px;margin:0 0 8px;font-size:.9rem;font-weight:700}
.hh-receipt-number b{display:block;color:#ee5700;font-size:clamp(1.55rem,5vw,2.55rem);font-weight:900;overflow-wrap:anywhere}
.hh-receipt-state{width:100%;position:relative;box-sizing:border-box;border:3px solid #ffda00;border-radius:40px;padding:.65rem .35rem;margin:8px 0 16px;background:linear-gradient(180deg,#fff06b 0%,#ff9c00 16%,#ff7500 45%,#e54b00 85%,#ffb600 100%);box-shadow:0 7px 0 #c73100,0 10px 13px #0003,inset 0 2px 3px #fff9;color:#fff;font-weight:900;font-size:clamp(1.12rem,3.9vw,2.5rem);line-height:1.15;text-shadow:0 3px 2px #783300;-webkit-text-stroke:.35px #783300;paint-order:stroke fill}
.hh-receipt-state:before,.hh-receipt-state:after{content:'✦';position:absolute;color:#fffbd3;text-shadow:0 0 9px #fff;font-size:1.05rem;line-height:1}
.hh-receipt-state:before{top:2px;left:9px}
.hh-receipt-state:after{bottom:2px;right:9px}
.hh-receipt-note{font-size:clamp(.82rem,2.3vw,1rem);font-weight:650;line-height:1.4;margin:0 0 7px}
.st-key-hh_receipt_wa{padding:2px 1px 8px}
.st-key-hh_receipt_wa button{
    --hh-depth:#086300;--hh-glow:#a6ff37;
    background:linear-gradient(180deg,#c1ff63 0%,#69f900 20%,#28db00 47%,#0d9f00 88%,#74ef00 100%)!important;
    color:white!important;border:2px solid #55d600!important;border-radius:25px!important;
    box-shadow:inset 0 2px 3px #fff9,0 6px 0 var(--hh-depth),0 10px 12px #0003;
    padding:.65rem .65rem;min-height:3.6rem;white-space:normal!important;animation:hh-confirm-press 2.5s ease-in-out infinite;
}
.st-key-hh_receipt_wa button p{font-family:Inter,'Arial Black',Arial,sans-serif!important;color:white!important;font-size:clamp(.9rem,2.65vw,1.18rem)!important;font-weight:900!important;line-height:1.2!important;text-shadow:0 2px 2px #075600}
.st-key-hh_receipt_wa button [data-testid="stIconMaterial"]{font-size:0!important;color:transparent!important;width:2.15rem!important;height:2.15rem!important;flex-shrink:0!important;background:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2032%2032%22%3E%3Cpath%20d%3D%22M16%203a13%2013%200%200%200-11.3%2019.5L3%2029l6.6-1.7A13%2013%200%201%200%2016%203Z%22%20fill%3D%22none%22%20stroke%3D%22white%22%20stroke-width%3D%222.5%22%20stroke-linejoin%3D%22round%22%2F%3E%3Cpath%20fill%3D%22white%22%20d%3D%22M10%209.1c.5-.6%201.1-.7%201.8-.7.5%200%20.9.2%201.2.8l1.4%203.2c.2.5.1.9-.3%201.4l-1%201.1c.8%201.6%202.3%203.1%204%204l1.2-1.3c.4-.4.8-.5%201.3-.3l3.2%201.5c.6.3.8.6.8%201.2%200%201.8-1.6%203.3-3.7%203.3-4.8%200-12-7.1-12-11.6%200-1%20.4-1.9%202.1-2.6Z%22%2F%3E%3C%2Fsvg%3E") center/contain no-repeat}
.st-key-hh_receipt_wa button:hover{filter:brightness(1.08)}
.st-key-hh_receipt_wa button:active{animation:none!important;transform:translateY(5px)}
@media(prefers-reduced-motion:reduce){.st-key-hh_receipt_wa button{animation:none!important}}

.st-key-hh_tracking_panel{background:#fff;border:3px solid #20b900;border-radius:22px;padding:14px 12px 18px;box-shadow:0 4px 8px #0001}
.hh-tracking{text-align:center;font-family:Inter,Arial,sans-serif;color:#252525}
.hh-tracking .hh-state{width:100%;box-sizing:border-box;margin:7px auto 13px}
.hh-track-stage{color:#ef710c;font-size:clamp(1rem,3.2vw,1.5rem);font-weight:900;margin:6px 0 12px}
.hh-track-heading{font-size:clamp(1rem,3vw,1.4rem);font-weight:900;margin:12px 0 8px;text-align:center;color:#222}
.hh-timeline{text-align:left;margin:0 auto;max-width:540px;padding:4px 10px 6px}
.hh-track-row{position:relative;display:flex;align-items:flex-start;gap:12px;min-height:52px;padding:0 0 10px;color:#858585}
.hh-track-row:not(:last-child):after{content:'';position:absolute;width:3px;left:15px;top:31px;bottom:-1px;background:#dedede}
.hh-track-row.done:not(:last-child):after{background:#24b91c}
.hh-track-dot{flex:0 0 33px;height:33px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:#eee;border:1px solid #ccc;color:#777;font-size:1.12rem;font-weight:900;z-index:1;box-sizing:border-box}
.hh-track-row.done{color:#147b10}.hh-track-row.done .hh-track-dot{background:linear-gradient(#74e842,#13a500);border-color:#25b919;color:white;box-shadow:0 2px 0 #0b7100}
.hh-track-row.current{color:#e96700}.hh-track-row.current .hh-track-dot{background:linear-gradient(#ffcc33,#ff7800);border-color:#ff9f00;color:white;box-shadow:0 2px 0 #b84900}
.hh-track-row.skipped{color:#686868}.hh-track-row.skipped .hh-track-dot{background:#f2f2f2}
.hh-track-text{font-size:clamp(.83rem,2.3vw,1rem);font-weight:800;line-height:1.25;padding-top:2px}
.hh-track-text small{display:block;font-weight:500;color:#666;font-size:.78rem;margin-top:4px}
.hh-track-text small.hh-track-description{color:#999;font-weight:400;font-size:.78rem;margin-top:3px}
.hh-delivery-box{text-align:left;border:1px solid #dedede;border-radius:12px;background:#fafafa;padding:12px;margin:5px 0 8px;overflow-wrap:anywhere}
.hh-delivery-box b{color:#222}.hh-delivery-box div{font-size:.9rem;color:#333;margin:3px 0 7px}
.hh-logistics{font-family:Inter,Arial,sans-serif;color:#222;border:1px solid #e2e2e2;border-radius:13px;padding:12px;background:#fff;margin:4px 0}
.hh-logistics-title{text-align:center;color:#ed710c;font-weight:900;font-size:clamp(1rem,3vw,1.4rem);margin-bottom:8px}
.hh-logistics-field{border-bottom:1px solid #eee;padding:7px 2px;overflow-wrap:anywhere}
.hh-logistics-field:last-child{border:0}
.hh-logistics-field small{display:block;color:#888;font-size:.78rem;font-weight:500}
.hh-logistics-field b{display:block;color:#222;font-size:.95rem;white-space:pre-wrap}
.st-key-hh_guide_download button{background:linear-gradient(#ffb22b,#ef710c)!important;color:white!important;font-weight:900!important;border:1px solid #e77600!important;border-radius:12px!important}
</style>
"""

def seconds_remaining(expires, at=None):
    now = at or datetime.now(timezone.utc)
    return max(0, math.ceil((datetime.fromisoformat(expires)-now).total_seconds()))

def clock_text(seconds):
    return f'{seconds//3600:02d}:{seconds//60%60:02d}:{seconds%60:02d}'

def banner(data):
    if data:
        try:
            with Image.open(io.BytesIO(data)) as im:
                st.image(im.copy(),use_container_width=True)
            return
        except Exception:
            pass
    st.markdown('<div class="hh-success-fallback">✓ TU ORDEN DE COMPRA FUE GENERADA CON EXITO<br/><span style="font-size:.82em;color:#222">Gracias por aprovechar nuestras HiperOfertas, ¡ El mejor precio de todo Bolivia !!</span></div>',unsafe_allow_html=True)


def receipt_received(o):
    return o['status']==STATES[0] and bool(o.get('receipt'))

def receipt_card(o):
    st.markdown(
        '<div class="hh-receipt-card"><div class="hh-receipt-check">'
        '<svg viewBox="0 0 100 100" aria-hidden="true"><path d="M25 50 L43 68 L76 31" fill="none" stroke="white" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
        '<div class="hh-receipt-title">¡TU COMPROBANTE DE PAGO FUE RECIBIDO CON EXITO!</div>'
        '<div class="hh-receipt-sub">Gracias por tu compra. Estamos verificando tu pago.</div>'
        '<div class="hh-receipt-number">N° DE ORDEN<b>'+html.escape(o['number'])+'</b></div>'
        '<div class="hh-receipt-state">PAGO EN VERIFICACIÓN</div>'
        '<div class="hh-receipt-note">Una vez confirmado tu pago, actualizaremos el estado de tu ORDEN DE COMPRA.</div></div>',
        unsafe_allow_html=True)

def whatsapp_contacts(o,demo=False,review=False):
    with st.container(key='hh_confirm_whatsapp'):
        if not review:st.markdown('<div class="hh-pay-help"><b>AVISANOS POR WHATSAPP</b></div>',unsafe_allow_html=True)
        if o['status'] in STATES[1:4]:
            message='Hola HIPER HOUSE. Deseo consultar el seguimiento de mi orden '+o['number']+'.'
        else:
            message=('Hola HIPER HOUSE. He cargado mi comprobante de pago de la orden ' if o.get('receipt') else 'Hola HIPER HOUSE. Deseo consultar mi orden ')+o['number']+'.'
        for phone in ('78096999','62409595'):
            if demo:
                st.button('WHATSAPP — '+phone,key='hh_demo_wa_'+phone,icon=':material/chat:',disabled=True,use_container_width=True)
            else:
                st.link_button('WHATSAPP — '+phone,'https://wa.me/591'+phone+'?text='+quote(message),icon=':material/chat:',use_container_width=True)
        if demo:st.caption('Accesos de demostración: no envían mensajes.')

def receipt_whatsapp(o,demo=False):
    key='hh_receipt_wa_open_'+o['number']
    with st.container(key='hh_receipt_wa'):
        if st.button('AVISANOS POR WHATSAPP PARA AGILIZAR TU ENVIO',key='hh_receipt_wa_btn_'+o['number'],icon=':material/chat:',use_container_width=True):
            st.session_state[key]=not st.session_state.get(key,False)
    if st.session_state.get(key,False):
        st.caption('Selecciona el número de WhatsApp.')
        whatsapp_contacts(o,demo,review=True)


def tracking_card(o):
    status=o['status']
    c=o.get('customer') or {}
    pickup=c.get('modalidad')==DELIVERY[0]
    stage=STATES.index(status)
    if stage==1:
        heading='¡TU PAGO FUE CONFIRMADO CON EXITO!'
        subtitle='Gracias por tu compra. Estamos preparando tus productos.'
        current='EN PREPARACIÓN PARA RECOJO' if pickup else 'EN PROCESO DE ENVIO'
    elif stage==2:
        heading='¡TU PEDIDO ESTÁ LISTO PARA RECOGER!' if pickup else '¡TU PEDIDO FUE ENVIADO!'
        subtitle='Puedes recoger tus productos en nuestra tienda en Oruro.' if pickup else 'Tus productos ya fueron despachados. Gracias por tu compra.'
        current='LISTO PARA RECOGER' if pickup else 'TUS PRODUCTOS HAN SIDO ENVIADOS'
    else:
        heading='¡TU COMPRA FUE ENTREGADA CON EXITO!'
        subtitle='Gracias por elegir HIPER HOUSE.'
        current='ENTREGADO AL CLIENTE'
    labels=['ORDEN DE COMPRA GENERADA','COMPROBANTE DE PAGO RECIBIDO','PAGO CONFIRMADO','EN PREPARACIÓN PARA RECOJO' if pickup else 'EN PROCESO DE ENVIO','LISTO PARA RECOGER' if pickup else 'TUS PRODUCTOS HAN SIDO ENVIADOS','ENTREGADO AL CLIENTE']
    active={1:3,2:4,3:5}[stage]
    rows=[]
    for idx,label in enumerate(labels):
        if idx==1 and not o.get('receipt'):
            label='COMPROBANTE DE PAGO'
            cls='skipped';mark='—';detail='Sin comprobante adjunto'
        elif idx<active or (stage==3 and idx==active):
            cls='done';mark='✓';detail='Completado'
        elif idx==active:
            cls='current';mark='›';detail='Estado actual'
        else:
            cls='';mark=str(idx+1);detail='Pendiente'
        description=''
        if not pickup and idx==3 and stage>=1:
            description='Estamos preparando tus productos para el envío'
        elif not pickup and idx==4 and stage>=2:
            description='Tus productos ya están camino a tu ciudad'
        description_html='<small class="hh-track-description">'+html.escape(description)+'</small>' if description else ''
        rows.append('<div class="hh-track-row '+cls+'"><div class="hh-track-dot">'+mark+'</div><div class="hh-track-text">'+html.escape(label)+description_html+'<small>'+detail+'</small></div></div>')
    fields=[('Modalidad de entrega',c.get('modalidad'))]
    if pickup:
        fields.extend([('Dirección de tienda','Calle Bolivar #390 - Entre Av. Brasil y Rajka Bakovic, Oruro'),('Teléfonos','78096999 | 62409595')])
    else:
        fields.append(('Ciudad del envío',c.get('destino')))
        if c.get('direccion'):fields.append(('Dirección de entrega',c['direccion']))
    fields_html=''.join('<div><b>'+html.escape(k)+':</b> '+html.escape(str(v))+'</div>' for k,v in fields if v)
    st.markdown(
        '<div class="hh-tracking"><div class="hh-receipt-check"><svg viewBox="0 0 100 100" aria-hidden="true"><path d="M25 50 L43 68 L76 31" fill="none" stroke="white" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
        '<div class="hh-receipt-title">'+html.escape(heading)+'</div><div class="hh-receipt-sub">'+html.escape(subtitle)+'</div>'
        '<div class="hh-receipt-number">N° DE ORDEN<b>'+html.escape(o['number'])+'</b></div>'
        '<div class="hh-state hh-green">'+('ENTREGADO AL CLIENTE' if stage==3 else 'PAGADO')+'</div>'
        +('<div class="hh-track-stage">'+html.escape(current)+'</div>' if stage!=3 else '')+
        '<div class="hh-track-heading">SEGUIMIENTO DE TU COMPRA</div><div class="hh-timeline">'+''.join(rows)+'</div>'
        '<div class="hh-track-heading">DATOS DE ENTREGA</div><div class="hh-delivery-box">'+fields_html+'</div></div>',
        unsafe_allow_html=True)
    if stage==1 and o.get('paid',0)!=o.get('total',0):
        st.warning('Tu orden tiene una diferencia de importe pendiente de conciliación. Consulta con HIPER HOUSE antes de realizar otro pago.')

def logistics_customer(o,demo=False,shipping_banner=None):
    d=o.get('logistics') or {}
    pickup=o.get('customer',{}).get('modalidad')==DELIVERY[0]
    fields=[('FECHA ESTIMADA PARA EL RECOJO','pickup_date'),('HORARIO PARA EL RECOJO','pickup_hours')] if pickup else [('TRANSPORTADORA','carrier'),('NÚMERO DE GUÍA','tracking_number'),('FECHA Y HORA DE DESPACHO','dispatched_at'),('ENTREGA ESTIMADA','estimated_date')]
    if o['status']==STATES[1]:
        fields=[(label,k) for label,k in fields if k!='dispatched_at']
    if o['status']==STATES[3]:
        fields.append(('FECHA Y HORA DE ENTREGA REAL','delivered_at'))
    fields.append(('OBSERVACIONES','customer_note'))
    rendered=''.join('<div class="hh-logistics-field"><small>'+label+'</small><b>'+html.escape(str(d[k]))+'</b></div>' for label,k in fields if d.get(k))
    show_shipping_banner=not pickup and o['status'] in STATES[2:4] and bool(shipping_banner)
    banner_shown=False
    if show_shipping_banner:
        try:
            with Image.open(io.BytesIO(shipping_banner)) as im:
                st.image(im.copy(),use_container_width=True)
            banner_shown=True
        except Exception:
            pass
    if rendered:
        title='INFORMACIÓN PARA EL RECOJO' if pickup else 'INFORMACIÓN DE TU ENVIO'
        heading='' if banner_shown else '<div class="hh-logistics-title">'+title+'</div>'
        st.markdown('<div class="hh-logistics">'+heading+rendered+'</div>',unsafe_allow_html=True)
    if not pickup and o['status'] in STATES[2:4]:
        with st.container(key='hh_guide_download'):
            if o.get('guide') and o.get('guide_mime') in ('application/pdf','image/png','image/jpeg'):
                ext={'application/pdf':'pdf','image/png':'png','image/jpeg':'jpg'}[o['guide_mime']]
                st.download_button('DESCARGAR GUÍA DE TRANSPORTE',o['guide'],'guia-'+o['number']+'.'+ext,o['guide_mime'],icon=':material/download:',use_container_width=True,on_click='ignore')
            elif demo:st.button('DESCARGAR GUÍA DE TRANSPORTE (PRUEBA)',disabled=True,key='guide_demo',use_container_width=True)
            else:st.caption('La guía de transporte se mostrará cuando HIPER HOUSE la registre.')

def tracking_whatsapp(o,demo=False):
    key='hh_tracking_wa_open_'+o['number']
    with st.container(key='hh_receipt_wa'):
        if st.button('CONSULTANOS POR WHATSAPP',key='hh_tracking_wa_btn_'+o['number'],icon=':material/chat:',use_container_width=True):
            st.session_state[key]=not st.session_state.get(key,False)
    if st.session_state.get(key,False):
        st.caption('Selecciona el número de WhatsApp.')
        whatsapp_contacts(o,demo,review=True)

def order_card(o,remaining=None):
    if o['status'] in RESERVATIONS:
        remaining=seconds_remaining(o['expires']) if remaining is None else remaining
        active=o['status']==RESERVED and remaining>0
        label=RESERVED if active else RESERVATION_EXPIRED
        detail=('¡TU PRODUCTO HA SIDO RESERVADO CON ÉXITO!' if active else 'Tu reserva ha vencido. Contacta con HIPER HOUSE para coordinar el saldo o la reactivación.')
        clock=f'{remaining//86400:02d} DÍAS · {remaining//3600%24:02d}:{remaining//60%60:02d}:{remaining%60:02d}'
        pending='<div class="hh-confirm-note">Nuevo comprobante recibido — PAGO EN VERIFICACIÓN. El saldo se actualiza tras la confirmación bancaria.</div>' if o.get('receipt') else ''
        st.markdown('<div class="hh-confirmation"><div class="hh-confirm-number"><span>N° DE ORDEN</span><b>'+html.escape(o['number'])+'</b></div><div class="hh-state '+('' if active else 'hh-red')+'">'+label+'</div><div class="hh-confirm-note">'+detail+'</div><div class="hh-confirm-label">Reserva hasta '+html.escape(local(o['expires']))+'</div>'+('<div class="hh-clock" role="timer">'+clock+'</div>' if active else '')+pending+'</div>',unsafe_allow_html=True)
        return
    if o['status'] in STATES[1:4]:
        tracking_card(o)
        return
    if receipt_received(o):
        receipt_card(o)
        return
    status=o['status'];waiting=status==STATES[0] and not o.get('receipt')
    if waiting and remaining==0:status=STATES[4];waiting=False
    color='hh-red' if status in STATES[4:] else 'hh-green' if status in STATES[1:4] else ''
    label='COMPROBANTE RECIBIDO — EN REVISIÓN' if status==STATES[0] and o.get('receipt') else status
    details=''
    if waiting:
        details='<div class="hh-confirm-label">Tiempo disponible para realizar tu pago</div><div class="hh-clock" role="timer">'+clock_text(remaining)+'</div><div class="hh-confirm-note">Realiza el pago antes del vencimiento de tu ORDEN DE COMPRA, antes que se agote el Stock.</div>'
    elif status==STATES[4]:
        details='<div class="hh-confirm-note">La orden ha vencido. Comunícate con HIPER HOUSE antes de realizar cualquier pago.</div>'
    st.markdown('<div class="hh-confirmation"><div class="hh-confirm-number"><span>N° DE ORDEN</span><b>'+html.escape(o['number'])+'</b></div><div class="hh-state '+color+'">'+html.escape(label)+'</div>'+details+'</div>',unsafe_allow_html=True)

@st.fragment(run_every=1)
def live_card(o,fetch=None):
    remaining=seconds_remaining(o['expires'])
    if fetch is not None:
        key='hh_status_check_'+o['number']
        last=st.session_state.get(key,0)
        if ((o['status']==STATES[0] and not o.get('receipt') or o['status']==RESERVED) and remaining==0) or time.monotonic()-last>=10:
            st.session_state[key]=time.monotonic()
            try:
                updated=fetch()
                if any(updated.get(k)!=o.get(k) for k in ('status','revision','expires','receipt','paid','updated')):
                    st.rerun()
            except PermissionError:
                st.rerun()
            except Exception:
                # Preserve the countdown and retry the status check on a later tick.
                pass
    order_card(o,remaining)

def purchase_screen(o,pdf,png,header_image=None,bank_qr=None,fetch=None,submit=None,demo=False,shipping_banner=None):
    with st.container(key='hh_confirmation_screen'):
        _purchase_screen(o,pdf,png,header_image,bank_qr,fetch,submit,demo,shipping_banner)

def _purchase_screen(o,pdf,png,header_image=None,bank_qr=None,fetch=None,submit=None,demo=False,shipping_banner=None):
    st.markdown(STYLE,unsafe_allow_html=True)
    if demo:st.warning('VISTA DE PRUEBA — no realizar pagos. No registra órdenes ni comprobantes.')
    if o['status'] in STATES[1:4]:
        with st.container(key='hh_tracking_panel'):
            live_card(o,fetch)
            logistics_customer(o,demo,shipping_banner)
            tracking_whatsapp(o,demo)
        return
    reviewing=receipt_received(o)
    if reviewing:
        with st.container(key='hh_receipt_panel'):
            live_card(o,fetch)
            receipt_whatsapp(o,demo)
        return
    if o['status']==STATES[0]:banner(header_image)
    live_card(o,fetch)
    if o['status'] in RESERVATIONS:
        st.markdown('<div class="hh-pay-title">TOTAL DE TU COMPRA</div><div class="hh-pay-total">'+html.escape(money(o['total']))+'</div><div class="hh-pay-title" style="color:#168d38">PAGO RECIBIDO Y CONFIRMADO</div><div class="hh-pay-total" style="color:#168d38">'+html.escape(money(o['paid']))+'</div><div class="hh-pay-title" style="color:#d00000">SALDO PENDIENTE DE PAGO</div><div class="hh-pay-total" style="color:#d00000">'+html.escape(money(o['total']-o['paid']))+'</div>',unsafe_allow_html=True)
    else:
        st.markdown('<div class="hh-pay-title">TOTAL A PAGAR</div><div class="hh-pay-total">'+html.escape(money(o['total']))+'</div>',unsafe_allow_html=True)
    with st.container(key='hh_confirm_pdf'):
        st.download_button('**PRESIONA AQUI PARA DESCARGAR TU** ORDEN DE COMPRA EN PDF',pdf,o['number']+'.pdf','application/pdf',key='hh_pdf_'+o['number'],icon=':material/download:',use_container_width=True,on_click='ignore')
    with st.container(key='hh_confirm_png'):
        st.download_button('**PRESIONA AQUI PARA DESCARGAR TU** ORDEN DE COMPRA EN IMAGEN PNG',png,o['number']+'.png','image/png',key='hh_png_'+o['number'],icon=':material/download:',use_container_width=True,on_click='ignore')
    if o['status'] in (STATES[0],RESERVED) and not o.get('receipt') and seconds_remaining(o['expires'])>0:
        st.divider()
        st.markdown('<div class="hh-pay-title">REALIZA TU PAGO</div>',unsafe_allow_html=True)
        if demo:
            st.markdown('<div class="hh-demo-qr">QR BANCARIO<br/>DE PRUEBA<br/>NO VÁLIDO PARA PAGOS</div>',unsafe_allow_html=True)
        elif bank_qr:
            _,mid,_=st.columns([1,2,1])
            with mid:st.image(bank_qr,use_container_width=True)
        else:st.warning('QR bancario pendiente de configuración. No realices pagos.')
        st.markdown('<div class="hh-pay-help">Escanea el QR desde tu aplicación bancaria.</div>' if not demo else '<div class="hh-pay-help">Espacio reservado para el QR bancario real.</div>',unsafe_allow_html=True)
        upload_suffix=o['number']+('_'+str(o['revision']) if o['status']==RESERVED else '')
        openkey='hh_open_receipt_'+upload_suffix
        with st.container(key='hh_confirm_upload'):
            if st.button('CARGA AQUI TU NUEVO COMPROBANTE DE PAGO' if o['status']==RESERVED else 'CARGA AQUI TU COMPROBANTE DE PAGO',key='hh_upload_'+upload_suffix,icon=':material/cloud_upload:',use_container_width=True,disabled=not demo and (not bank_qr or submit is None)):
                st.session_state[openkey]=True
        if st.session_state.get(openkey):
            up=st.file_uploader('Selecciona la imagen o el PDF de tu comprobante',type=['pdf','png','jpg','jpeg'],key='hh_receipt_'+upload_suffix)
            if demo:
                if up:st.success('Archivo seleccionado para la prueba. No se enviará ni guardará.')
                if st.button('SIMULAR ENVÍO DEL COMPROBANTE',key='hh_demo_submit_receipt',disabled=up is None,use_container_width=True):
                    st.session_state['confirmation_demo_receipt']=True
                    st.rerun()
            elif st.button('ENVIAR COMPROBANTE',key='hh_send_'+upload_suffix,disabled=up is None or submit is None or not bank_qr,use_container_width=True):
                try:
                    submit(up)
                    st.rerun()
                except (ValueError,PermissionError) as e:st.error(str(e))
    if not reviewing:whatsapp_contacts(o,demo)
    with st.expander('VER ORDEN DE COMPRA',expanded=False):
        st.image(png,use_container_width=True)
