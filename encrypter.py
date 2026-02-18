import tools
import os
from cryptography.fernet import Fernet, MultiFernet
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305, AESGCM, AESCCM
from pymongo import MongoClient
from Crypto.Random import get_random_bytes

from datetime import datetime
import base64  # If key is in bytes
client = MongoClient("mongodb://localhost:27017/")
db = client['secure_storage']
files_collection = db['files']
print("Databases:", client.list_database_names())
print("Collections:", db.list_collection_names())

def Algo1(data, key):
	f = Fernet(key)
	with open("raw_data/store_in_me.enc", "wb") as target_file:
		secret_data = f.encrypt(data)
		target_file.write(secret_data)

def Algo1_extented(filename, key1, key2):
	f = MultiFernet([Fernet(key1), Fernet(key2)])
	source_filename = 'files/' + filename
	target_filename = 'encrypted/' + filename

	with open(source_filename, 'rb') as file:
		raw = file.read()  # Read binary data

	secret_data = f.encrypt(raw)
	with open(target_filename, 'wb') as target_file:
		target_file.write(secret_data)

def Algo2(filename, key, nonce):
	aad = b"authenticated but unencrypted data"
	chacha = ChaCha20Poly1305(key)
	source_filename = 'files/' + filename
	target_filename = 'encrypted/' + filename

	with open(source_filename, 'rb') as file:
		raw = file.read()

	secret_data = chacha.encrypt(nonce, raw, aad)
	with open(target_filename, 'wb') as target_file:
		target_file.write(secret_data)

def Algo3(filename, key, nonce):
	aad = b"authenticated but unencrypted data"
	aesgcm = AESGCM(key)
	source_filename = 'files/' + filename
	target_filename = 'encrypted/' + filename

	with open(source_filename, 'rb') as file:
		raw = file.read()

	secret_data = aesgcm.encrypt(nonce, raw, aad)
	with open(target_filename, 'wb') as target_file:
		target_file.write(secret_data)

def Algo4(filename, key):
    aad = b"authenticated but unencrypted data"
    source_filename = 'files/' + filename
    target_filename = 'encrypted/' + filename + '.aesccm'

    chunk_size = 60000  # Safe for 13-byte nonce
    with open(source_filename, 'rb') as file_in, open(target_filename, 'wb') as file_out:
        while True:
            chunk = file_in.read(chunk_size)
            if not chunk:
                break

            nonce = get_random_bytes(13)  # Generate new 13-byte nonce for each chunk
            aesccm = AESCCM(key)

            encrypted_chunk = aesccm.encrypt(nonce, chunk, aad)

            # Save nonce and encrypted chunk lengths so we can decrypt later
            file_out.write(len(nonce).to_bytes(1, 'big'))     # 1 byte = nonce size
            file_out.write(nonce)
            file_out.write(len(encrypted_chunk).to_bytes(4, 'big'))  # 4 bytes = encrypted length
            file_out.write(encrypted_chunk)

    print(f"[✅] {filename} encrypted with AES-CCM and saved to {target_filename}")

def encrypter(uploaded_filename, db):
    import os
    from datetime import datetime
    import base64
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305, AESGCM, AESCCM
    from Crypto.Random import get_random_bytes
    import tools

    os.makedirs('encrypted', exist_ok=True)
    os.makedirs('raw_data', exist_ok=True)

    # Clean folders before starting
    tools.empty_folder('key')
    tools.empty_folder('encrypted')

    # Generate encryption keys and nonces
    key_1 = Fernet.generate_key()
    key_1_1 = Fernet.generate_key()
    key_1_2 = Fernet.generate_key()
    key_2 = ChaCha20Poly1305.generate_key()
    key_3 = AESGCM.generate_key(bit_length=128)
    key_4 = AESCCM.generate_key(bit_length=128)
    nonce13 = os.urandom(13)
    nonce12 = os.urandom(12)

    # Get list of files to encrypt
    files = sorted(tools.list_dir('files'))

    # Apply different encryption algorithm based on file index
    for index in range(len(files)):
        if index % 4 == 0:
            Algo1_extented(files[index], key_1_1, key_1_2)
        elif index % 4 == 1:
            Algo2(files[index], key_2, nonce12)
        elif index % 4 == 2:
            Algo3(files[index], key_3, nonce12)
        else:
            Algo4(files[index], key_4)

    # Bundle all keys and nonces into one
    secret_information = b":::::".join([
        key_1_1,
        key_1_2,
        key_2,
        key_3,
        key_4,
        nonce12,
        nonce13
    ])

    # Encrypt the bundle using Algo1 and save it
    Algo1(secret_information, key_1)

    # Save the master key (key_1) to a file
    with open("./key/Taale_Ki_Chabhi.pem", "wb") as public_key:
        public_key.write(key_1)

    with open('./key/My_Key.pem', 'wb') as f:
        f.write(key_1)

    print("🗝️ Key stored in './key/Taale_Ki_Chabhi.pem'")

    # Save key data and metadata to MongoDB
    key_b64 = base64.b64encode(key_1).decode()
    print("Inserting into Mongo:", uploaded_filename)

    db['files'].insert_one({
        "filename": uploaded_filename,
        "key_data": key_b64,
        "restored": False,
        "timestamp": datetime.now()
    })

    print("📝 Metadata saved to MongoDB.")

    # Save filename into meta_data.txt for restore use
    with open('raw_data/meta_data.txt', 'w') as meta_file:
        meta_file.write(f"filename={uploaded_filename}\n")
        meta_file.write("algorithm=hybrid\n")

    print(f"\n🔐 Encryption complete. {len(files)} parts stored in 'encrypted/'")
    print("🔎 Encrypted folder contents:")
    print(os.listdir('encrypted'))
