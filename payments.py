"""Independent payment review, using the existing order records."""
import io
import streamlit as st
from PIL import Image
from sqlalchemy.exc import SQLAlchemyError
from core import STATES, RESERVED, RESERVATION_EXPIRED, RESERVATIONS, cents, money, local
from order_management import read_rows, preview_rows, table_html, filter_rows, REVIEW

def payment_controls(o,store,side_effect,prefix,allow_without_receipt=False):
    if o['status'] not in (STATES[0],STATES[4],*RESERVATIONS):return
    n=o['number']
    with st.container():
        st.subheader('VERIFICAR PAGO')
        st.caption('Confirma la recepción efectiva del dinero en tu cuenta bancaria. El comprobante por sí solo no acredita el pago.')
        st.metric('Importe de la orden',money(o['total']))
        if o.get('receipt') and o.get('receipt_revision')!=o['revision']:
            st.warning('El comprobante corresponde a una versión anterior de esta orden. Revisa los importes antes de confirmar.')
        if not o.get('receipt'):
            if not allow_without_receipt:return
            st.warning('Esta orden no tiene comprobante adjunto. Solo confirma si verificaste el ingreso en tu cuenta.')
        paid=st.number_input('Importe efectivamente recibido (Bs)',min_value=0.0,value=0.0,step=0.01,format='%.2f',key=prefix+'amount')
        verified=st.checkbox('He verificado el ingreso efectivo del dinero y su correspondencia con esta orden.',key=prefix+'verified')
        amount=cents(paid)
        balance=o['total']-o['paid']
        reserved=o['status'] in RESERVATIONS
        if reserved:
            st.metric('Pagos confirmados acumulados',money(o['paid']))
            st.metric('Saldo pendiente de pago',money(balance))
            st.caption('Introduce únicamente el nuevo importe recibido, no el acumulado.')
        matches=amount==balance
        partial=0<amount<balance
        needs_term=o['status']!=RESERVED
        days=7
        availability=True
        if (partial and needs_term) or (matches and o['status']==RESERVATION_EXPIRED):
            availability=st.checkbox('Confirmo que los productos están disponibles para la reserva o su reactivación.',key=prefix+'available')
            if partial:days=st.number_input('Duración de la reserva (días)',min_value=1,max_value=365,value=7,step=1,key=prefix+'days')
        if amount>balance:st.warning('El importe supera el saldo pendiente. Verifica antes de registrar.')
        if partial:
            st.write('Nuevo saldo pendiente: '+money(balance-amount)+' | Acumulado: '+money(o['paid']+amount))
        label='REGISTRAR NUEVO PAGO PARCIAL' if reserved else 'CONFIRMAR PAGO PARCIAL Y ACTIVAR RESERVA'
        if st.button(label,disabled=not (verified and partial and availability),key=prefix+'partial',use_container_width=True):
            try:
                store.reservation_payment(n,amount,int(days),o['updated'],availability)
                side_effect('Pago parcial confirmado',store.get(n,admin=True))
                st.session_state['notice']='Pago parcial registrado: '+n
                st.rerun()
            except ValueError as e:st.error(str(e))
        if st.button('CONFIRMAR PAGO TOTAL' if not reserved else 'CONFIRMAR PAGO DEL SALDO TOTAL',type='primary',disabled=not verified or not matches or amount<=0 or not availability or o['status']==STATES[4],key=prefix+'confirm',use_container_width=True):
            try:
                if reserved:store.reservation_payment(n,amount,int(days),o['updated'],availability)
                else:store.transition(n,STATES[1],amount,note='Ingreso bancario verificado',expected_updated=o['updated'])
                side_effect('Pago confirmado',store.get(n,admin=True))
                st.session_state['notice']='Pago confirmado: '+n
                st.rerun()
            except ValueError as e:st.error(str(e))
        if o.get('receipt'):
            with st.expander('RECHAZAR COMPROBANTE'):
                reason=st.text_area('Motivo del rechazo (registro interno)',key=prefix+'reason',max_chars=1000)
                confirm=st.checkbox('Confirmo el rechazo del comprobante.',key=prefix+'reject_check')
                if st.button('RECHAZAR COMPROBANTE',disabled=not reason.strip() or not confirm,key=prefix+'reject'):
                    try:
                        store.reject_receipt(n,reason.strip(),expected_updated=o['updated'])
                        side_effect('Comprobante rechazado',store.get(n,admin=True))
                        st.session_state['notice']='Comprobante rechazado: '+n
                        st.rerun()
                    except ValueError as e:st.error(str(e))

def payments_admin(store,side_effect):
    st.markdown('<div class="hh-title">VERIFICACIÓN DE PAGOS</div>',unsafe_allow_html=True)
    demo=st.toggle('Vista de prueba (datos ficticios, solo consulta)',key='hh_pay_demo')
    if demo:st.warning('DEMOSTRACIÓN: no se realizan cambios ni se confirman pagos reales.')
    try:rows=preview_rows() if demo else read_rows(store)
    except SQLAlchemyError:
        st.error('No se pudo consultar los pagos. Actualiza la página e intenta nuevamente.')
        return
    pending=[o for o in rows if o['status'] in (STATES[0],*RESERVATIONS) and o.get('receipt')]
    c1,c2=st.columns(2)
    c1.metric('Comprobantes pendientes',len(pending))
    c2.metric('Importe por verificar',money(sum(o['total']-o['paid'] for o in pending)))
    query=st.text_input('Buscar por orden, cliente, carnet o celular',key='hh_pay_search')
    matched=filter_rows(pending,REVIEW,query)
    if not matched:st.info('No hay comprobantes pendientes que coincidan con la búsqueda.');return
    st.dataframe([{'Orden':o['number'],'Cliente':o['customer']['nombre'],'Registro':local(o['created']),'Total':money(o['total'])} for o in matched],hide_index=True,use_container_width=True)
    by={o['number']:o for o in matched}
    n=st.selectbox('Selecciona el comprobante que deseas revisar',['']+list(by),format_func=lambda x:x+' · '+by[x]['customer']['nombre'] if x else '— Selecciona una orden —',key='hh_pay_select_demo' if demo else 'hh_pay_select')
    if not n:return
    o=by[n] if demo else store.get(n,admin=True)
    st.divider();st.subheader(n)
    st.text('Cliente: '+o['customer']['nombre'])
    st.text('CI: '+o['customer'].get('ci',''))
    st.text('Celular: '+o['customer'].get('celular',''))
    for i in o['items']:st.write(str(i['qty'])+' × '+i['name']+' · '+money(i['subtotal']))
    if demo:
        st.caption('Ejemplo de comprobante. No existe un archivo de pago real.')
        st.metric('Importe de la orden',money(o['total']))
        st.number_input('Importe efectivamente recibido (Bs)',min_value=0.0,value=0.0,disabled=True,key='hh_pay_demo_amount')
        st.checkbox('He verificado el ingreso efectivo del dinero.',disabled=True,key='hh_pay_demo_verified')
        st.button('CONFIRMAR PAGO (PRUEBA)',disabled=True)
        return
    if o['status'] not in (STATES[0],*RESERVATIONS) or not o.get('receipt'):
        st.info('Esta orden ya no está pendiente de revisión. Actualiza la página.');return
    mime=o.get('receipt_mime');ext={'image/png':'png','image/jpeg':'jpg','application/pdf':'pdf'}.get(mime)
    if ext:
        if mime in ('image/png','image/jpeg'):
            try:
                with Image.open(io.BytesIO(o['receipt'])) as im:st.image(im.copy(),use_container_width=True)
            except Exception:st.caption('Descarga el comprobante para revisarlo.')
        st.download_button('DESCARGAR COMPROBANTE',o['receipt'],'comprobante-'+n+'.'+ext,mime,key='hh_pay_download_'+n)
    else:st.warning('Formato de comprobante no reconocido.')
    payment_controls(o,store,side_effect,'hh_pay_'+n+'_'+o['updated']+'_')
