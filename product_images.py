"""Normalize product images without stretching or removing transparency."""
import base64
import io
from PIL import Image, ImageOps, UnidentifiedImageError

PREFIX='data:image/png;base64,'
MAX_UPLOAD=10*1024*1024

def _canvas(data,size):
    if not data or len(data)>MAX_UPLOAD:
        raise ValueError('La imagen debe pesar como máximo 10 MB.')
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.format not in ('PNG','JPEG','WEBP'):
                raise ValueError('Formato de imagen no admitido. Usa PNG, JPG o WEBP.')
            if source.width*source.height>30_000_000:
                raise ValueError('Imagen demasiado grande. Usa una resolución de hasta 30 megapíxeles.')
            im=ImageOps.exif_transpose(source).convert('RGBA')
            im.thumbnail((size,size),Image.Resampling.LANCZOS)
            canvas=Image.new('RGBA',(size,size),(0,0,0,0))
            canvas.paste(im,((size-im.width)//2,(size-im.height)//2))
            b=io.BytesIO();canvas.save(b,'PNG',optimize=True)
            return b.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
        raise ValueError('No se pudo leer la imagen. Verifica que sea un archivo válido.') from exc

def photo_data(data):
    return PREFIX+base64.b64encode(_canvas(data,800)).decode('ascii')

def order_photo(photo):
    # Embed a compact snapshot; never fetch external URLs when rendering an order.
    if not isinstance(photo,str) or not photo.startswith(PREFIX):return ''
    try:
        raw=base64.b64decode(photo[len(PREFIX):],validate=True)
        return PREFIX+base64.b64encode(_canvas(raw,180)).decode('ascii')
    except (ValueError,OSError):return ''
