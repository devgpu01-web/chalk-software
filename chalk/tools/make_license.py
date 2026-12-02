"""Usage: python tools/make_license.py ABCD-1234-EF56-7890   (the client's Machine ID)"""
import base64, re, sys
from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
if len(sys.argv) < 2: sys.exit('Give the client Machine ID, e.g. python tools/make_license.py ABCD-1234-EF56-7890')
mid = sys.argv[1].strip().upper()
if not re.fullmatch(r'[0-9A-F]{4}(-[0-9A-F]{4}){3}', mid): sys.exit(f'"{mid}" is not a valid Machine ID. It looks like 294B-CA35-70C0-1F3E')
k = Ed25519PrivateKey.from_private_bytes(base64.b64decode(open('private.key').read()))
pub = base64.b64encode(k.public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw)).decode()
m = re.search(r"PUBLIC_KEY = '([^']*)'", open('core/licensing.py').read())
if not m or m.group(1) != pub: print('WARNING: this private.key does not match PUBLIC_KEY in core/licensing.py. Exes built from this folder will reject the key.\n')
t = base64.b32encode(k.sign(mid.encode())).decode().rstrip('=')
print('\nActivation key for ' + mid + ' (send as ONE line of plain text):\n\n' + '-'.join(t[i:i + 5] for i in range(0, len(t), 5)) + '\n')
