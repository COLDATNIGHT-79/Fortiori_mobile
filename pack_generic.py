import os
import lzma
import argparse
import secrets
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--input", required=True)
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()

    key = secrets.token_bytes(32)
    iv = secrets.token_bytes(16)
    print("KEY:", key.hex())
    print("IV:", iv.hex())

    archive_data = b""
    for root, _, files in os.walk(args.input):
        for filename in sorted(files):
            if filename.startswith('.'):
                continue
            path = os.path.join(root, filename)
            with open(path, "rb") as f:
                raw = f.read()
            
            fn_bytes = filename.encode("utf-8")
            archive_data += len(fn_bytes).to_bytes(2, "big") + fn_bytes
            archive_data += len(raw).to_bytes(4, "big") + raw
            print(f"Packed: {filename}")

    compressed = lzma.compress(archive_data, preset=1)
    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(compressed) + padder.finalize()

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    encrypted = encryptor.update(padded_data) + encryptor.finalize()

    with open(args.output, "wb") as f:
        f.write(encrypted)

if __name__ == "__main__":
    main()
