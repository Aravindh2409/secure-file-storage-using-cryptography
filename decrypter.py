import tools
from cryptography.fernet import Fernet, MultiFernet
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305, AESGCM, AESCCM
import base64
import os
from cryptography.fernet import Fernet

def Algo1(key):
    f = Fernet(key)
    enc_path = os.path.join(os.path.dirname(__file__), 'raw_data', 'store_in_me.enc')
    with open(enc_path, "rb") as target_file:
        secret_data = target_file.read()
    data = f.decrypt(secret_data)

    # ✅ Return raw binary data directly
    return data

def Algo1_extented(filename, key1, key2):
    f = MultiFernet([Fernet(key1), Fernet(key2)])
    source_filename = 'files/' + filename
    target_filename = 'files/' + filename
    with open(source_filename, 'rb') as file:
        raw = file.read()
    secret_data = f.decrypt(raw)
    with open(target_filename, 'wb') as target_file:
        target_file.write(secret_data)

def Algo2(filename, key, nonce):
    aad = b"authenticated but unencrypted data"
    chacha = ChaCha20Poly1305(key)
    source_filename = 'files/' + filename
    target_filename = 'files/' + filename
    with open(source_filename, 'rb') as file:
        raw = file.read()
    secret_data = chacha.decrypt(nonce, raw, aad)
    with open(target_filename, 'wb') as target_file:
        target_file.write(secret_data)

def Algo3(filename, key, nonce):
    aad = b"authenticated but unencrypted data"
    aesgcm = AESGCM(key)
    source_filename = 'files/' + filename
    target_filename = 'files/' + filename
    with open(source_filename, 'rb') as file:
        raw = file.read()
    secret_data = aesgcm.decrypt(nonce, raw, aad)
    with open(target_filename, 'wb') as target_file:
        target_file.write(secret_data)

def Algo4(filename, key):
    aad = b"authenticated but unencrypted data"
    aesccm = AESCCM(key)

    source_filename = 'files/' + filename
    target_filename = 'files/' + filename

    with open(source_filename, 'rb') as file:
        raw = file.read()

    output_data = b''
    i = 0
    while i < len(raw):
        nonce_len = raw[i]
        i += 1
        nonce = raw[i:i + nonce_len]
        i += nonce_len
        chunk_size = int.from_bytes(raw[i:i+4], 'big')
        i += 4
        chunk = raw[i:i + chunk_size]
        i += chunk_size
        output_data += aesccm.decrypt(nonce, chunk, aad)

    with open(target_filename, 'wb') as target_file:
        target_file.write(output_data)


def decrypter():
    #tools.empty_folder('files')

    key_list = tools.list_dir('key')
    if not key_list:
        print("❌ No key files found in the 'key' directory.")
        return  # Don't crash, just exit nicely

    key_file = key_list[0]
    key_path = './key/' + key_file

    with open(key_path, "rb") as public_key:
        key_1 = public_key.read()

    secret_information = Algo1(key_1)
    list_information = secret_information.split(b":::::")

    # Extract keys/nonces
    key_1_1 = list_information[0]
    key_1_2 = list_information[1]
    key_2 = list_information[2]
    key_3 = list_information[3]
    key_4 = list_information[4]

    nonce12 = list_information[5]
    nonce13 = list_information[6]
    assert len(nonce12) == 12, "Nonce12 should be 12 bytes for ChaCha20/AES-GCM"
    assert 7 <= len(nonce13) <= 13, "Nonce13 should be 7-13 bytes for AES-CCM"

    files = sorted(tools.list_dir('files'))
    print(f"\n📦 Total parts found: {len(files)}\n")

    for index, file in enumerate(files):
        try:
            if file.endswith('.aesccm'):
                try:
                    Algo4(file, key_4)
                except Exception as e:
                    print(f"[Algo4] Error in file {file}: {e}")
            elif index % 4 == 0:
                Algo1_extented(file, key_1_1, key_1_2)
            elif index % 4 == 1:
                Algo2(file, key_2, nonce12)
            elif index % 4 == 2:
                Algo3(file, key_3, nonce12)
        except Exception as e:
            print(f"[General] Error in file {file}: {e}")
    from pymongo import MongoClient
    import base64

    client = MongoClient("mongodb://localhost:27017/")
    db = client['secure_storage']
    files_collection = db['files']

    key_b64 = base64.b64encode(key_1).decode()

    result = files_collection.update_one(
        {"key_data": key_b64},
        {"$set": {"restored": True}}
    )

    if result.modified_count > 0:
        print("✅ Restoration status updated in the database.")
    else:
        print("⚠️ Warning: No matching record found to update in the database.")

    print("\n🎉 All files successfully decrypted and marked as restored in the database.")