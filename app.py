from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from database import Database
from datetime import datetime
import socket
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'realtime_app_secret_key_2024'
socketio = SocketIO(app, cors_allowed_origins="*")

# Inisialisasi database
db = Database()

# Store active connections
active_connections = {}

def get_local_ip():
    """Mendapatkan IP address lokal untuk akses dari device lain"""
    try:
        # Membuat socket temporary untuk mendapatkan IP lokal
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # Google DNS
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return "127.0.0.1"

def get_network_info():
    """Mendapatkan informasi network untuk akses dari device lain"""
    local_ip = get_local_ip()
    port = 5000
    
    network_info = {
        'local_ip': local_ip,
        'port': port,
        'local_url': f"http://127.0.0.1:{port}",
        'network_url': f"http://{local_ip}:{port}",
        'accessible': local_ip != "127.0.0.1"
    }
    
    return network_info

@app.route('/')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    network_info = get_network_info()
    return render_template('index.html', 
                         user=session['user'],
                         network_info=network_info)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user' in session:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = db.verify_user(username, password)
        
        if user:
            session['user'] = user
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error='Username atau password salah!')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user' in session:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        name = request.form['name']
        email = request.form['email']
        
        if db.create_user(username, password, name, email):
            return redirect(url_for('login'))
        else:
            return render_template('register.html', error='Username sudah digunakan!')
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    if 'user' in session:
        db.remove_online_user(user_id=session['user']['id'])
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/profile')
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('profile.html', user=session['user'])

@app.route('/berita-acara')
def beritaacara():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('beritaacara.html', user=session['user'])

@app.route('/input-nilai')
def inputnilai():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('inputnilai.html', user=session['user'])

@app.route('/absensi')
def absensi():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('absensi.html', user=session['user'])

@app.route('/data-peserta')
def datapeserta():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('datapeserta.html', user=session['user'])

# Route untuk menampilkan form tambah peserta
@app.route('/search-peserta')
def search_peserta():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    try:
        search_term = request.args.get('q', '')
        kompetisi_filter = request.args.get('kompetisi', '')
        status_filter = request.args.get('status', '')
        
        # Ambil semua data dulu
        all_peserta = db.get_all_peserta()
        
        # Filter data
        filtered_peserta = []
        for peserta in all_peserta:
            # Filter berdasarkan pencarian
            if search_term:
                search_lower = search_term.lower()
                if (search_lower not in peserta['nama'].lower() and 
                    search_lower not in peserta['asal_sekolah'].lower()):
                    continue
            
            # Filter berdasarkan kompetisi
            if kompetisi_filter and peserta['jenis_kompetisi'] != kompetisi_filter:
                continue
            
            # Filter berdasarkan status kehadiran
            if status_filter == 'hadir' and not peserta['hadir']:
                continue
            if status_filter == 'tidak-hadir' and peserta['hadir']:
                continue
            
            filtered_peserta.append(peserta)
        
        return jsonify({
            'success': True,
            'data': filtered_peserta,
            'total': len(filtered_peserta)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/tambah-peserta', methods=['POST'])
def tambah_peserta():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        
        nama = data.get('nama', '').strip()
        jenis_kompetisi = data.get('jenis_kompetisi', '')
        asal_sekolah = data.get('asal_sekolah', '').strip()
        hadir = data.get('hadir', False)
        final = data.get('final', False)
        konsumsi = data.get('konsumsi', False)
        
        # Validasi
        if not nama or not jenis_kompetisi or not asal_sekolah:
            return jsonify({
                'success': False,
                'message': 'Nama, jenis kompetisi, dan asal sekolah harus diisi!'
            }), 400
        
        # Simpan ke database
        peserta_id = db.tambah_peserta(
            nama=nama,
            jenis_kompetisi=jenis_kompetisi,
            asal_sekolah=asal_sekolah,
            hadir=hadir,
            final=final,
            konsumsi=konsumsi
        )
        
        if peserta_id:
            return jsonify({
                'success': True,
                'message': 'Peserta berhasil ditambahkan!',
                'data': {'id': peserta_id}
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Gagal menambahkan peserta!'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Terjadi error: {str(e)}'
        }), 500

@app.route('/hapus-peserta/<int:peserta_id>', methods=['DELETE'])
def hapus_peserta(peserta_id):
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    try:
        success = db.delete_peserta(peserta_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Peserta berhasil dihapus!'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Gagal menghapus peserta!'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Terjadi error: {str(e)}'
        }), 500

@app.route('/update-peserta/<int:peserta_id>', methods=['PUT'])
def update_peserta(peserta_id):
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        
        # Update data
        success = db.update_peserta(
            peserta_id=peserta_id,
            nama=data.get('nama'),
            jenis_kompetisi=data.get('jenis_kompetisi'),
            asal_sekolah=data.get('asal_sekolah'),
            hadir=data.get('hadir'),
            final=data.get('final'),
            konsumsi=data.get('konsumsi')
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Data peserta berhasil diupdate!'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Gagal mengupdate data peserta!'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Terjadi error: {str(e)}'
        }), 500
        
@app.route('/get-peserta/<int:peserta_id>')
def get_peserta(peserta_id):
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    try:
        peserta = db.get_peserta_by_id(peserta_id)
        
        if peserta:
            return jsonify({
                'success': True,
                'data': peserta
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Peserta tidak ditemukan!'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Terjadi error: {str(e)}'
        }), 500
        
@app.route('/network-info')
def network_info():
    """API endpoint untuk mendapatkan informasi network"""
    info = get_network_info()
    return jsonify(info)

# Socket.IO Events
@socketio.on('connect')
def handle_connect():
    """Handle new WebSocket connection"""
    if 'user' in session:
        user_id = session['user']['id']
        username = session['user']['username']
        name = session['user']['name']
        
        # Add user to online users
        db.add_online_user(user_id, request.sid, username)
        active_connections[request.sid] = user_id
        
        # Join general room
        join_room('general')
        
        # Notify others about new user
        online_users = db.get_online_users()
        emit('user_joined', {
            'user_id': user_id,
            'username': username,
            'name': name,
            'online_users': online_users,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        }, room='general', include_self=False)
        
        # Send current online users to the new user
        emit('online_users_update', {
            'online_users': online_users
        }, room=request.sid)
        
        print(f"User {username} connected with SID: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    """Handle WebSocket disconnection"""
    user_id = active_connections.get(request.sid)
    
    if user_id:
        user = db.get_user_by_id(user_id)
        if user:
            # Remove from online users
            db.remove_online_user(sid=request.sid)
            
            # Notify others about user leaving
            online_users = db.get_online_users()
            emit('user_left', {
                'user_id': user_id,
                'username': user['username'],
                'name': user['name'],
                'online_users': online_users,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }, room='general')
            
            print(f"User {user['username']} disconnected")
    
    # Remove from active connections
    active_connections.pop(request.sid, None)

@socketio.on('send_message')
def handle_send_message(data):
    """Handle new chat message"""
    if 'user' not in session:
        return
    
    user_id = session['user']['id']
    username = session['user']['username']
    name = session['user']['name']
    message = data.get('message', '').strip()
    room = data.get('room', 'general')
    
    if message:
        # Save message to database
        message_id = db.save_message(user_id, username, message, room)
        
        # Prepare message data
        message_data = {
            'id': message_id,
            'user_id': user_id,
            'username': username,
            'name': name,
            'message': message,
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'room': room
        }
        
        # Broadcast message to room
        emit('new_message', message_data, room=room)
        
        print(f"Message from {username}: {message}")

@socketio.on('typing')
def handle_typing(data):
    """Handle typing indicators"""
    if 'user' in session:
        username = session['user']['username']
        name = session['user']['name']
        is_typing = data.get('is_typing', False)
        room = data.get('room', 'general')
        
        emit('user_typing', {
            'username': username,
            'name': name,
            'is_typing': is_typing,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        }, room=room, include_self=False)

@socketio.on('join_room')
def handle_join_room(data):
    """Handle joining a specific room"""
    if 'user' in session:
        room = data.get('room', 'general')
        join_room(room)
        
        emit('room_joined', {
            'room': room,
            'username': session['user']['username'],
            'timestamp': datetime.now().strftime('%H:%M:%S')
        }, room=request.sid)

if __name__ == '__main__':
    network_info = get_network_info()
    
    print("=" * 60)
    print("🚀 REAL-TIME APP SERVER STARTING...")
    print("=" * 60)
    print(f"📍 Local Access:    {network_info['local_url']}")
    
    if network_info['accessible']:
        print(f"🌐 Network Access:  {network_info['network_url']}")
        print("💡 Other devices can access using the Network URL above")
    else:
        print("❌ Network access not available (WiFi/LAN not connected)")
    
    print("=" * 60)
    print("📝 Demo Accounts:")
    print("   👤 admin / admin123")
    print("   👤 user1 / password123") 
    print("   👤 user2 / password123")
    print("=" * 60)
    
    # Jalankan server dengan host '0.0.0.0' untuk akses dari network
    socketio.run(
        app, 
        debug=True, 
        host='0.0.0.0',  # Penting: agar bisa diakses dari device lain
        port=5000,
        allow_unsafe_werkzeug=True
    )