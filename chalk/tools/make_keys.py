"""Creates your key pair ONCE and writes the public key into core/licensing.py automatically.
If private.key already exists it is never overwritten (a new pair would break every exe you delivered)."""
import base64, os, re, sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
if os.path.exists('private.key'):
    k = Ed25519PrivateKey.from_private_bytes(base64.b64decode(open('private.key').read())); print('private.key already exists - kept as is.')
else:
    k = Ed25519PrivateKey.generate()
    open('private.key', 'w').write(base64.b64encode(k.private_bytes(s.Encoding.Raw, s.PrivateFormat.Raw, s.NoEncryption())).decode())
    print('Created private.key  -  BACK IT UP IN TWO PLACES. Never give it to a client.')
pub = base64.b64encode(k.public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw)).decode()
f = Path('core/licensing.py'); t = f.read_text(); n = re.sub(r"PUBLIC_KEY = '[^']*'", f"PUBLIC_KEY = '{pub}'", t, count=1)
if n != t: f.write_text(n); print('Public key written into core/licensing.py')
else: print('core/licensing.py already has the matching public key')
