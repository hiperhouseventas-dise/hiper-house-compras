import io, html, base64
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, Flowable
from PIL import Image as PILImage
import fitz
from core import money, local, STATES, RESERVED, RESERVATION_EXPIRED, RESERVATIONS, DELIVERY, TZ

ORANGE=colors.HexColor('#f26308')
BLACK=colors.HexColor('#101010')
GRAY=colors.HexColor('#d9d9d9')
LINE=colors.HexColor('#c6c6c6')
LIGHT=colors.HexColor('#ededed')
DARK=colors.HexColor('#292929')
FOOTER=['La presente ORDEN DE COMPRA, solo tiene validez de 2 horas, no constituye una Reserva de Producto por mas tiempo','La disponibilidad del producto esta sujeta el momento de usted concretar el pago','Recomendamos concretar el pago de tu compra de manera inmediata para garantizar la disponibilidad de tus productos']

class SectionBar(Flowable):
    def __init__(self,label,width,orange_width=None,center=False):
        Flowable.__init__(self)
        self.label=label;self.width=width;self.height=19
        self.orange_width=min(width,orange_width or max(204,len(label)*7.5+22))
        self.center=center
    def draw(self):
        c=self.canv;h=self.height;ow=self.orange_width
        c.setFillColor(GRAY);c.roundRect(0,1,self.width,h-2,4,fill=1,stroke=0)
        c.setFillColor(ORANGE)
        p=c.beginPath();p.moveTo(0,0);p.lineTo(ow-13,0);p.lineTo(ow,h);p.lineTo(5,h);p.curveTo(2,h,0,h-2,0,h-5);p.close()
        c.drawPath(p,fill=1,stroke=0)
        c.setFillColor(colors.white);c.setFont('Helvetica-Bold',13)
        if self.center:c.drawCentredString((ow-12)/2,5,self.label)
        else:c.drawString(12,5,self.label)

class DemoProduct(Flowable):
    def __init__(self,kind):
        Flowable.__init__(self);self.width=43;self.height=39;self.kind=kind
    def draw(self):
        c=self.canv;c.setStrokeColor(colors.HexColor('#666666'));c.setFillColor(colors.HexColor('#c8cbd0'))
        if self.kind=='tv':
            c.roundRect(1,7,41,28,2,fill=1,stroke=1);c.setFillColor(DARK);c.rect(4,10,35,22,fill=1,stroke=0);c.line(17,7,12,3);c.line(26,7,31,3)
        elif self.kind=='fridge':
            c.roundRect(12,1,19,37,2,fill=1,stroke=1);c.line(12,26,31,26);c.line(16,30,16,34);c.line(16,10,16,23)
        else:
            c.roundRect(8,1,27,36,2,fill=1,stroke=1);c.line(8,29,35,29);c.setFillColor(DARK);c.circle(21.5,15,10,fill=1,stroke=0);c.setFillColor(colors.HexColor('#919ba4'));c.circle(21.5,15,7,fill=1,stroke=0)
        c.setFont('Helvetica',4.5);c.setFillColor(BLACK);c.drawCentredString(21.5,0,'DEMO')

def pdf_order(o,logo=None,qr=None,demo=False):
    buf=io.BytesIO();w,h=A4
    # A4, 12 pt margins plus 6 pt frame padding on each side.
    width=w-36
    doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=12,rightMargin=12,topMargin=44,bottomMargin=49)
    story=[]
    def esc(v):return html.escape(str(v if v is not None and v!='' else '—')).replace('\n','<br/>')
    def p(v,size=10,bold=False,color=BLACK,align=0,markup=False):
        return Paragraph(str(v) if markup else esc(v),ParagraphStyle('hh',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,leading=size*1.16,textColor=color,alignment=align,spaceAfter=0,splitLongWords=True))
    def image(data,maxw,maxh,preserve=False):
        im=PILImage.open(io.BytesIO(data))
        if preserve:
            b=io.BytesIO(data)
        else:
            im.thumbnail((1600,1600))
            b=io.BytesIO();im.save(b,'PNG');b.seek(0)
        iw,ih=im.size;scale=min(maxw/iw,maxh/ih)
        obj=Image(b,width=iw*scale,height=ih*scale);obj.hAlign='LEFT';return obj
    def table(rows,cols,extra=(),**kwargs):
        t=Table(rows,colWidths=cols,hAlign='LEFT',**kwargs)
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]+list(extra)))
        return t
    def section(name,rows):
        t=table([[p(k,10,True),p('' if k.endswith(':') else ':',10,True,align=1,markup=True),p(v,10)] for k,v in rows],[width*.33,14,width*.67-14],[('BACKGROUND',(0,0),(0,-1),LIGHT),('BOX',(0,0),(-1,-1),.55,LINE),('LINEBELOW',(0,0),(-1,-2),.45,LINE),('LINEAFTER',(0,0),(0,-1),.5,colors.white)])
        story.extend([KeepTogether([SectionBar(name,width),t]),Spacer(1,8)])
    status=o['status']
    reserved=status in RESERVATIONS
    sc='#f26308' if status==RESERVED else '#a87900' if status==STATES[0] else '#c82121' if status in (STATES[4],STATES[5],RESERVATION_EXPIRED) else '#148a39'
    state_html=('<font color="#148a39">PAGADO</font> | <font color="#ef710c">EN PROCESO DE ENVIO</font>' if status==STATES[1] else '<font color="'+sc+'">'+esc(status)+'</font>')
    rightw=width*.31;leftw=width-rightw-8
    left=[image(logo,176,60) if logo else p('HIPER HOUSE',26,True,ORANGE),Spacer(1,3),p('IMPORTADORA Y DISTRIBUIDORA DE EQUIPOS PARA EL HOGAR - HIPERHOUSE SRL | Nit 300 948 027',7),Spacer(1,2),p('ORURO: Calle Bolivar #390 - Entre Av. Brasil y Rajka Bakovic | Tel. 78096999 | 62409595',7.4)]
    meta=table([[p('<b>N° Orden:</b> <font color="#f26308"><b>'+esc(o['number'])+'</b></font>',10,markup=True)],
                [p('<b>Fecha y hora:</b> <font color="#f26308"><b>'+esc(local(o['created']))+'</b></font>',9,markup=True)],
                [p('<b>Estado:</b> <b>'+state_html+'</b>',9,markup=True)]],[rightw],[('BACKGROUND',(0,0),(-1,-1),LIGHT),('LINEBELOW',(0,0),(-1,-2),3,colors.white)])
    expiry=datetime.fromisoformat(o['expires'])
    original_expiry=datetime.fromisoformat(o['created'])+timedelta(hours=2)
    expiry_label='VALIDO POR 2 HORAS HASTA:' if expiry==original_expiry else 'VALIDEZ AMPLIADA HASTA:'
    if reserved:expiry_label='RESERVA VÁLIDA HASTA:' if status==RESERVED else 'RESERVA VENCIDA EL:'
    expiry_text=expiry.astimezone(TZ).strftime('%d/%m/%Y | %H:%M Hrs.')
    red=colors.HexColor('#d00000')
    right=[meta,Spacer(1,3),p(expiry_label,8.5,True,red,align=2),p(expiry_text,8.5,False,red,align=2)]
    header=table([[left,'',right]],[leftw,8,rightw],[('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),0),('VALIGN',(0,0),(-1,-1),'TOP')])
    story.extend([header,Spacer(1,7)])
    if demo:story.extend([p('DEMOSTRACIÓN — SIN VALIDEZ COMERCIAL',8,True,ORANGE,1),Spacer(1,4)])
    c=o['customer']
    section('DATOS DEL CLIENTE',[('Nombres y Apellidos',c['nombre']),('Carnet de Identidad',c['ci']),('Numero de Celular/WhatsApp',c['celular']),('Ciudad',c['ciudad'])])
    section('DATOS PARA LA FACTURA',[('Razon Social o Nombre',c['razon']),('NIT',c['nit'])])
    delivery=[('Modalidad de Envio',c['modalidad'])]
    if c['modalidad'] in DELIVERY[1:]:
        delivery.append(('CIUDAD DEL ENVIO:',c['destino']))
        if c['direccion']:delivery.append(('DIRECCION DE ENTREGA:',c['direccion']))
        delivery.append(('Tiempo de Entrega','Hasta 24 Horas' if c['modalidad']==DELIVERY[1] else 'Hasta 24 - 48 Horas'))
    section('DATOS DE ENVÍO',delivery)
    bar=SectionBar('DETALLE DE LA COMPRA',width,240);bar.keepWithNext=True
    story.extend([bar,Spacer(1,4)])
    prodw=width*.55;qtyw=width*.10;pricew=width*.17;totalw=width-prodw-qtyw-pricew
    rows=[[p('Producto',11,True,colors.white,1),p('Cant.',11,True,colors.white,1),p('P. Unitario',10,True,colors.white,1),p('Total',11,True,colors.white,1)]]
    for i in o['items']:
        name=i['name'];kind='tv' if 'TELEVIS' in name.upper() else 'fridge' if 'REFRIG' in name.upper() else 'washer'
        thumb=None
        if str(i.get('photo','')).startswith('data:image/png;base64,'):
            try:thumb=image(base64.b64decode(i['photo'].split(',',1)[1],validate=True),43,39)
            except Exception:pass
        if thumb is None and demo and not o.get('real_catalog_preview'):thumb=DemoProduct(kind)
        details=('<b>'+esc(name)+'</b><br/>'+esc(i.get('description') or '')+'<br/><font color="#d00000">Modelo: '+esc(i['model'])+' | Cód.: '+esc(i['code'])+'</font>')
        if thumb:
            prod=table([[thumb,p(details,9,markup=True)]],[52,prodw-64],[('LEFTPADDING',(0,0),(-1,-1),1),('RIGHTPADDING',(0,0),(-1,-1),1),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),0)])
        else:prod=p(details,9,markup=True)
        rows.append([prod,p(i['qty'],10,align=1),p(money(i['offer']),10,align=2),p(money(i['subtotal']),10,align=2)])
    story.append(table(rows,[prodw,qtyw,pricew,totalw],[('BACKGROUND',(0,0),(-1,0),DARK),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#fafafa')]),('GRID',(0,0),(-1,-1),.55,LINE)],repeatRows=1))
    tw=width*.46
    totals=table([[p('Subtotal',11,True),p(money(o['total']),11,True,align=2)],[p('Envío',11,True),p('GRATIS (Bs. 0,00)',10,True,ORANGE,2)],[p('TOTAL',16,True,colors.white),p(money(o['total']),16,True,colors.white,2)]],[tw*.36,tw*.64],[('BACKGROUND',(0,0),(-1,1),LIGHT),('BACKGROUND',(0,0),(0,1),GRAY),('LINEBELOW',(0,0),(-1,1),1,colors.white),('BACKGROUND',(0,2),(-1,2),ORANGE)])
    totals.hAlign='RIGHT'
    if reserved:
        # Retain the approved original total, append the reservation figures only.
        balance_table=table([[p('PAGO RECIBIDO',9,True,colors.white),p(money(o['paid']),11,True,colors.white,2)],[p('SALDO PENDIENTE',9,True,colors.white),p(money(o['total']-o['paid']),11,True,colors.white,2)]],[tw*.48,tw*.52],[('BACKGROUND',(0,0),(-1,0),colors.HexColor('#198b3e')),('BACKGROUND',(0,1),(-1,1),red)])
        balance_table.hAlign='RIGHT'
    if status in (STATES[0],RESERVED) and not o.get('receipt') and (qr or demo):
        payw=tw;qrw=width-payw-12
        qr_side=min(215 if demo else 230,qrw-16)
        instructions=[totals,Spacer(1,9)]
        if reserved:instructions.extend([balance_table,Spacer(1,5)])
        elif o.get('paid'):instructions.extend([p('Pago confirmado: '+money(o['paid'])+' | Diferencia: '+money(o['total']-o['paid']),9,True),Spacer(1,5)])
        instructions.extend([SectionBar('INSTRUCCIONES DE PAGO',payw,220),Spacer(1,6)])
        steps=['Escanea el QR de pago con tu aplicación bancaria.','Realiza el pago por el monto total de <font color="#f26308"><b>'+esc(money(o['total']))+'</b></font>.','Carga la imagen de tu comprobante de pago, en el enlace privado de tu N° DE ORDEN : <font color="#f26308"><b>'+esc(o['number'])+'</b></font>, y <b>avisanos por Whatsapp</b> para agilizar tu envio.']
        if reserved:steps[1]='Completa el saldo pendiente de <font color="#f26308"><b>'+esc(money(o['total']-o['paid']))+'</b></font> antes del vencimiento de tu reserva.'
        if demo:instructions.extend([p('DOCUMENTO DE PRUEBA — NO REALIZAR PAGOS',8,True,ORANGE),Spacer(1,3)])
        for idx,step in enumerate(steps,1):
            instructions.append(table([[p(str(idx),10,True,colors.white,1),p(step,9.5,markup=True)]],[20,payw-20],[('BACKGROUND',(0,0),(0,0),ORANGE),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2)]));instructions.append(Spacer(1,3))
        if demo:
            code=table([[p('ESPACIO PARA QR BANCARIO<br/><b>NO VÁLIDO PARA PAGOS</b>',9,False,BLACK,1,True)]],[qr_side],[('BOX',(0,0),(-1,-1),.8,LINE),('BACKGROUND',(0,0),(-1,-1),LIGHT)],rowHeights=[qr_side]);code.hAlign='CENTER'
        else:
            code=image(qr,qr_side,qr_side,preserve=True);code.hAlign='CENTER'
        qrbox=[SectionBar('QR DE PAGO',qrw,qrw-12,True),Spacer(1,4),code,Spacer(1,2),p('QR de demostración' if demo else 'Escanea para realizar tu pago',8,False,BLACK,1)]
        block=table([[qrbox,'',instructions]],[qrw,12,payw],[('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),0),('VALIGN',(0,0),(-1,-1),'TOP'),('ALIGN',(0,0),(0,0),'CENTER'),('LINEBEFORE',(1,0),(1,0),.6,LINE)])
        story.extend([Spacer(1,3),KeepTogether([block])])
    else:
        story.extend([Spacer(1,3),totals,Spacer(1,9)])
        if reserved:story.extend([balance_table,Spacer(1,5),p('Comprobante en revisión.' if o.get('receipt') else 'Contacta con HIPER HOUSE antes de realizar otro pago.',9,True)])
        elif o.get('paid'):story.extend([p('Pago confirmado: '+money(o['paid'])+' | Diferencia: '+money(o['total']-o['paid']),9,True),Spacer(1,5)])
        if status==STATES[0]:story.append(p('Comprobante en revisión.' if o.get('receipt') else 'QR bancario pendiente de configuración. No realizar pagos.',9,True))
    def frame(cv,d):
        cv.setFillColor(colors.black);cv.rect(0,h-40,w,40,fill=1,stroke=0)
        cv.setFillColor(ORANGE);cv.setFont('Helvetica-Bold',30);cv.drawCentredString(w/2,h-30,'ORDEN DE COMPRA')
        cv.setFillColor(colors.black);cv.rect(0,0,w,42,fill=1,stroke=0)
        cv.setFillColor(colors.white);cv.setFont('Helvetica-Bold',7.2)
        footer=FOOTER if not reserved else ['La presente ORDEN DE COMPRA registra el anticipo confirmado y el saldo pendiente de la reserva.','Completa el saldo dentro del plazo acordado con HIPER HOUSE.','Si la reserva vence, comunícate con nosotros para coordinar el saldo y el tratamiento del anticipo.']
        for k,s in enumerate(footer):cv.drawCentredString(w/2,30-k*10,s)
        cv.setFont('Helvetica',6);cv.drawRightString(w-5,2,str(d.page))
    doc.build(story,onFirstPage=frame,onLaterPages=frame)
    return buf.getvalue()

def png_order(pdf):
    with fitz.open(stream=pdf,filetype='pdf') as d:
        ims=[]
        for page in d:
            pix=page.get_pixmap(matrix=fitz.Matrix(4,4),alpha=False);ims.append(PILImage.frombytes('RGB',(pix.width,pix.height),pix.samples))
        image=PILImage.new('RGB',(max(i.width for i in ims),sum(i.height for i in ims)), 'white');y=0
        for i in ims:image.paste(i,(0,y));y+=i.height
        b=io.BytesIO();image.save(b,'PNG');return b.getvalue()
