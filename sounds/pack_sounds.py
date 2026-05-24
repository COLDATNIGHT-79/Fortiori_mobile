import os
import lzma
import argparse  # --- NEW ---
import secrets
import subprocess
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding



def main():
    # --- NEW: Argument parsing to specify input/output ---
    parser = argparse.ArgumentParser(description="Pack, compress, and encrypt a sound theme folder into a single DLL file.")
    parser.add_argument("-i", "--input", required=True, help="Path to the input folder containing the theme's sound and music files.")
    parser.add_argument("-o", "--output", required=True, help="Path for the output DLL file (e.g., 'royal.dll').")
    args = parser.parse_args()

    if not os.path.isdir(args.input):
        print(f"❌ Error: Input directory not found at '{args.input}'")
        return

    # --- Generate a unique key and IV for this specific DLL ---
    key = secrets.token_bytes(32)
    iv = secrets.token_bytes(16)
    print(f"--- 🔑 FOR '{os.path.basename(args.output)}' ---")
    print("=== SAVE THIS AES KEY & IV ===")
    print("KEY:", key.hex())
    print("IV:", iv.hex())
    print("==============================")

    archive_data = b""

    # --- MODIFIED: Use the input path provided by the user ---
    for root, _, files in os.walk(args.input):
        for filename in sorted(files):
            if not (filename.endswith(".ogg") or filename.endswith(".mp3") or filename.endswith(".wav")):
                continue
            
            path = os.path.join(root, filename)
            temp_opus = path + ".temp.opus"
        
            bitrate = "128k" if any(x in filename for x in ["Fortiori", "MainMenu", "Day", "Night", "Boss", "GameOver", "Shop", "Win", "Popup"]) else "96k"
            
            try:
                # Use subprocess to convert audio files to Opus format
                result = subprocess.run([
                    "ffmpeg", "-i", path, "-c:a", "libopus", "-b:a", bitrate, 
                    "-vbr", "on", "-compression_level", "10", "-y", temp_opus
                ], check=True, capture_output=True)
                
                with open(temp_opus, "rb") as f:
                    raw = f.read()
                os.remove(temp_opus)
                
                # --- MODIFIED: Calculate relative path from the correct input folder ---
                relative_path = os.path.relpath(path, args.input)
                new_filename = os.path.splitext(relative_path)[0] + ".opus"
                fn_bytes = new_filename.encode("utf-8")
            
            except subprocess.CalledProcessError as e:
                # Fallback if ffmpeg fails
                stderr_text = e.stderr.decode('utf-8', errors='ignore') if e.stderr else 'No stderr output.'
                print(f"⚠️ FFmpeg failed for '{path}'. Using original file. Error: {stderr_text}")
                with open(path, "rb") as f:
                    raw = f.read()
                # --- MODIFIED: Calculate relative path from the correct input folder ---
                relative_path = os.path.relpath(path, args.input)
                fn_bytes = relative_path.encode("utf-8")
                new_filename = relative_path # for the print statement
            
            archive_data += len(fn_bytes).to_bytes(2, "big") + fn_bytes
            archive_data += len(raw).to_bytes(4, "big") + raw
            print(f"Packed: {path} -> {len(raw)} bytes as {new_filename}")


    # Using preset=1 for a much faster, lighter compression.
    compressed = lzma.compress(archive_data, preset=1)

    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(compressed) + padder.finalize()

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    encrypted = encryptor.update(padded_data) + encryptor.finalize()

    # --- MODIFIED: Write to the output file specified by the user ---
    with open(args.output, "wb") as f:
        f.write(encrypted)

    print(f"\n✅ Final: {args.output} = {len(encrypted)/1024/1024:.2f} MB")

if __name__ == "__main__":
    main()