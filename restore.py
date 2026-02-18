import os
import tools

def restore():
    tools.empty_folder('restored_file')

    try:
        meta_file_path = os.path.join(os.path.dirname(__file__), 'raw_data', 'meta_data.txt')
        print(meta_file_path)

        filename = None
        with open(meta_file_path, 'r') as meta_data:
            for row in meta_data:
                if row.startswith('filename='):
                    filename = row.strip().split('=', 1)[1]
                    break

        if not filename:
            raise ValueError("meta_data.txt is malformed or missing filename.")

        # Use only the base filename (no directory) for restoration
        base_filename = os.path.basename(filename)
        address = os.path.join('restored_file', base_filename)
        list_of_files = sorted(tools.list_dir('files'))

        with open(address, 'wb') as writer:
            for file in list_of_files:
                path = os.path.join('files', file)
                with open(path, 'rb') as reader:
                    writer.write(reader.read())

        tools.empty_folder('files')
    except FileNotFoundError:
        print("❌ meta_data.txt file not found.")
    except Exception as e:
        print(f"❌ Restore failed: {e}")
