"""
generate_key.py
Creates an RSA key pair for Snowflake key-pair authentication.

- Private key is saved to:  C:\\Users\\<you>\\.snowflake\\pipeline_key.p8   (keep secret, never commit)
- Public key is printed so you can paste it into Snowflake.

Run once:  python extract/generate_key.py
"""

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

key_dir = Path.home() / ".snowflake"
key_dir.mkdir(exist_ok=True)
private_key_path = key_dir / "pipeline_key.p8"

if private_key_path.exists():
    raise SystemExit(f"A key already exists at {private_key_path}. Delete it first if you want a new one.")

# 1. Generate the key pair
private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# 2. Save the private key (stays on your computer)
private_key_path.write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
)

# 3. Print the public key in the format Snowflake wants (no header/footer, one line)
public_pem = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
).decode()
public_key_one_line = "".join(
    line for line in public_pem.splitlines() if "PUBLIC KEY" not in line
)

print(f"Private key saved to: {private_key_path}\n")
print("Public key (paste this into Snowflake):\n")
print(public_key_one_line)