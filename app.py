import os
from flask import Flask, request, redirect, url_for, render_template, send_file, flash
from werkzeug.utils import secure_filename
import tools
import divider as dv
import encrypter as enc
import decrypter as dec
import restore as rst
import shutil
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client['secure_storage']  # Your database name
files_collection = db['files']  # Your collection name

UPLOAD_FOLDER = './uploads/'
UPLOAD_KEY = './key/'
ALLOWED_EXTENSIONS = set(['pem'])

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['UPLOAD_KEY'] = UPLOAD_KEY
app.secret_key = 'supersecretkey'  # Needed for flashing messages

def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def start_encryption(filename):
    upload_folder = "uploads"
    uploaded_file_path = os.path.join(upload_folder, filename)

    # Ensure target folder exists
    os.makedirs("files", exist_ok=True)

    # Auto-rename logic to avoid name collisions
    base, ext = os.path.splitext(filename)
    dest_path = os.path.join("files", filename)
    counter = 1
    while os.path.exists(dest_path):
        new_filename = f"{base}_{counter}{ext}"
        dest_path = os.path.join("files", new_filename)
        counter += 1

    # Move uploaded file to 'files/' directory
    shutil.move(uploaded_file_path, dest_path)

    # Now run the encryption on the new filename
    print(f"✅ File saved at: {dest_path}")
    enc.encrypter(dest_path, db)

    return render_template('success.html')




def start_decryption():
    dec.decrypter()
    tools.empty_folder('key')
    rst.restore()
    return render_template('restore_success.html')

@app.route('/return-key/My_Key.pem')
def return_key():
    list_directory = tools.list_dir('key')
    filename = './key/' + list_directory[0]
    return send_file(filename, download_name='My_Key.pem', as_attachment=True)

@app.route('/return-file/')
def return_file():
    list_directory = os.listdir('./restored_file')
    if not list_directory:
        return "❌ No restored files found. Please decrypt a file first.", 404
    filename = './restored_file/' + list_directory[0]
    print("****************************************")
    print(list_directory[0])
    print("****************************************")
    return send_file(filename, download_name=list_directory[0], as_attachment=True)

@app.route('/download/')
def downloads():
    return render_template('download.html')

@app.route('/upload')
def call_page_upload():
    return render_template('upload.html')

@app.route('/home')
def back_home():
    tools.empty_folder('key')
    tools.empty_folder('restored_file')
    return render_template('index.html')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/data', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return 'NO FILE SELECTED'

        if file:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            print(f"✅ File saved at: {os.path.join(app.config['UPLOAD_FOLDER'], filename)}")
            print("📂 Upload folder now contains:", os.listdir(app.config['UPLOAD_FOLDER']))

            response = start_encryption(filename)
            tools.empty_folder('uploads')
            return response

        return 'Invalid File Format!'

@app.route('/download_data', methods=['GET', 'POST'])
def upload_key():
    tools.empty_folder('key')
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return 'NO FILE SELECTED'
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_KEY'], file.filename))
            return start_decryption()
        return 'Invalid File Format !'

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8000, debug=True)
