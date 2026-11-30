import getpass,hashlib,secrets
p=getpass.getpass('Nueva contraseña de administración (mínimo 14 caracteres): ')
if len(p)<14:raise SystemExit('Usa al menos 14 caracteres.')
if p!=getpass.getpass('Repetir contraseña: '):raise SystemExit('No coincide.')
salt=secrets.token_bytes(16)
print('admin_password_hash = "'+salt.hex()+'$'+hashlib.pbkdf2_hmac('sha256',p.encode(),salt,600000).hex()+'"')
