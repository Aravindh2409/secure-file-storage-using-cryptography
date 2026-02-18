import tools
import os

def divide(filename):
    FILE = './files/' + filename
    print(f"📂 Dividing: {FILE}")

    if not os.path.exists(FILE):
        print(f"❌ ERROR: File not found - {FILE}")
        return

    tools.empty_folder('raw_data')

    MAX = 1024 * 32                     # 32 KB - max chunk size
    BUF = 50 * 1024 * 1024 * 1024       # 50 GB - memory buffer size

    chapters = 0
    uglybuf = b''                      # should be bytes for binary read/write
    os.makedirs('raw_data', exist_ok=True)
    meta_data_path = os.path.join('raw_data', 'meta_data.txt')
    file__name = os.path.basename(FILE)

    with open(meta_data_path, 'w') as meta_data:
        meta_data.write("File_Name=%s\n" % file__name)

        with open(FILE, 'rb') as src:
            while True:
                target_path = os.path.join('files', f'SECRET{chapters:07d}')
                with open(target_path, 'wb') as target_file:
                    written = 0
                    if uglybuf:
                        target_file.write(uglybuf)
                        written += len(uglybuf)
                        uglybuf = b''

                    while written < MAX:
                        chunk = src.read(min(BUF, MAX - written))
                        if not chunk:
                            break
                        target_file.write(chunk)
                        written += len(chunk)

                    uglybuf = src.read(1)
                    if not uglybuf:
                        break
                chapters += 1

        meta_data.write("chapters=%d" % chapters)
