import sqlite3
import hashlib
from datetime import datetime

class Database:
    def __init__(self, db_name='realtimeapp.db'):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        """Membuat koneksi ke database"""
        return sqlite3.connect(self.db_name)

    def init_db(self):
        """Inisialisasi database dan tabel"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Peserta table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS peserta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                jenis_kompetisi TEXT NOT NULL,
                asal_sekolah TEXT NOT NULL,
                hadir BOOLEAN DEFAULT 0,
                final BOOLEAN DEFAULT 0,
                konsumsi BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Online users table (untuk kompatibilitas dengan kode Flask yang ada)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS online_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                sid TEXT NOT NULL,
                username TEXT NOT NULL,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Insert sample users jika belum ada
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            sample_users = [
                ('admin', self.hash_password('admin123'), 'Administrator', 'admin@example.com'),
                ('user1', self.hash_password('password123'), 'John Doe', 'john@example.com'),
                ('user2', self.hash_password('password123'), 'Jane Smith', 'jane@example.com'),
                ('gmsaw', self.hash_password('12345'), 'GM Saw', 'gmsaw@example.com')
            ]
            cursor.executemany('''
                INSERT INTO users (username, password, name, email)
                VALUES (?, ?, ?, ?)
            ''', sample_users)

        # Insert sample peserta jika belum ada
        cursor.execute("SELECT COUNT(*) FROM peserta")
        if cursor.fetchone()[0] == 0:
            sample_peserta = [
                ('Ahmad Rizki', 'Programming', 'SMA Negeri 1 Jakarta', 1, 1, 1),
                ('Siti Aminah', 'Robotics', 'SMA Negeri 2 Bandung', 1, 0, 1),
                ('Budi Santoso', 'Mathematics', 'SMA Negeri 3 Surabaya', 0, 0, 0),
                ('Dewi Lestari', 'Science', 'SMA Negeri 4 Yogyakarta', 1, 1, 1),
                ('Rudi Hermawan', 'English', 'SMA Negeri 5 Medan', 1, 0, 1),
                ('Maya Sari', 'Art', 'SMA Negeri 6 Semarang', 0, 0, 0),
                ('Fajar Nugroho', 'Programming', 'SMA Negeri 7 Makassar', 1, 1, 0),
                ('Citra Dewi', 'Robotics', 'SMA Negeri 8 Denpasar', 1, 0, 1),
                ('Hendra Pratama', 'Mathematics', 'SMA Negeri 9 Malang', 0, 0, 0),
                ('Lina Marlina', 'Science', 'SMA Negeri 10 Bogor', 1, 1, 1)
            ]
            cursor.executemany('''
                INSERT INTO peserta (nama, jenis_kompetisi, asal_sekolah, hadir, final, konsumsi)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', sample_peserta)

        conn.commit()
        conn.close()

    def hash_password(self, password):
        """Hash password menggunakan SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_user(self, username, password):
        """Verifikasi kredensial user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, name, email FROM users 
            WHERE username = ? AND password = ?
        ''', (username, self.hash_password(password)))
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return {
                'id': user[0],
                'username': user[1],
                'name': user[2],
                'email': user[3]
            }
        return None

    # Methods untuk online users (untuk kompatibilitas)
    def add_online_user(self, user_id, sid, username):
        """Menambahkan user ke daftar online"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO online_users (user_id, sid, username)
                VALUES (?, ?, ?)
            ''', (user_id, sid, username))
            conn.commit()
        except Exception as e:
            print(f"Error adding online user: {e}")
        finally:
            conn.close()

    def remove_online_user(self, sid=None, user_id=None):
        """Menghapus user dari daftar online"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if sid:
                cursor.execute('DELETE FROM online_users WHERE sid = ?', (sid,))
            if user_id:
                cursor.execute('DELETE FROM online_users WHERE user_id = ?', (user_id,))
            conn.commit()
        except Exception as e:
            print(f"Error removing online user: {e}")
        finally:
            conn.close()

    def get_online_users(self):
        """Mendapatkan daftar user online"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_id, username, joined_at 
            FROM online_users 
            ORDER BY joined_at
        ''')
        
        users = cursor.fetchall()
        conn.close()
        
        formatted_users = []
        for user in users:
            formatted_users.append({
                'user_id': user[0],
                'username': user[1],
                'joined_at': user[2]
            })
        
        return formatted_users

    def create_user(self, username, password, name, email):
        """Membuat user baru"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO users (username, password, name, email)
                VALUES (?, ?, ?, ?)
            ''', (username, self.hash_password(password), name, email))
            
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_user_by_id(self, user_id):
        """Mendapatkan user berdasarkan ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, name, email FROM users WHERE id = ?
        ''', (user_id,))
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return {
                'id': user[0],
                'username': user[1],
                'name': user[2],
                'email': user[3]
            }
        return None

    # Methods untuk tabel peserta
    def tambah_peserta(self, nama, jenis_kompetisi, asal_sekolah, hadir=False, final=False, konsumsi=False):
        """Menambahkan peserta baru"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO peserta (nama, jenis_kompetisi, asal_sekolah, hadir, final, konsumsi)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (nama, jenis_kompetisi, asal_sekolah, hadir, final, konsumsi))
            
            conn.commit()
            peserta_id = cursor.lastrowid
            conn.close()
            return peserta_id
        except Exception as e:
            print(f"Error adding peserta: {e}")
            return None

    def get_all_peserta(self):
        """Mendapatkan semua data peserta"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, nama, jenis_kompetisi, asal_sekolah, hadir, final, konsumsi, created_at, updated_at
            FROM peserta 
            ORDER BY nama
        ''')
        
        peserta_list = cursor.fetchall()
        conn.close()
        
        formatted_peserta = []
        for peserta in peserta_list:
            formatted_peserta.append({
                'id': peserta[0],
                'nama': peserta[1],
                'jenis_kompetisi': peserta[2],
                'asal_sekolah': peserta[3],
                'hadir': bool(peserta[4]),
                'final': bool(peserta[5]),
                'konsumsi': bool(peserta[6]),
                'created_at': peserta[7],
                'updated_at': peserta[8]
            })
        
        return formatted_peserta

    def get_peserta_by_id(self, peserta_id):
        """Mendapatkan peserta berdasarkan ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, nama, jenis_kompetisi, asal_sekolah, hadir, final, konsumsi, created_at, updated_at
            FROM peserta WHERE id = ?
        ''', (peserta_id,))
        
        peserta = cursor.fetchone()
        conn.close()
        
        if peserta:
            return {
                'id': peserta[0],
                'nama': peserta[1],
                'jenis_kompetisi': peserta[2],
                'asal_sekolah': peserta[3],
                'hadir': bool(peserta[4]),
                'final': bool(peserta[5]),
                'konsumsi': bool(peserta[6]),
                'created_at': peserta[7],
                'updated_at': peserta[8]
            }
        return None

    def update_peserta(self, peserta_id, nama=None, jenis_kompetisi=None, asal_sekolah=None, 
                      hadir=None, final=None, konsumsi=None):
        """Update data peserta"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Build dynamic update query
            update_fields = []
            params = []
            
            if nama is not None:
                update_fields.append("nama = ?")
                params.append(nama)
            if jenis_kompetisi is not None:
                update_fields.append("jenis_kompetisi = ?")
                params.append(jenis_kompetisi)
            if asal_sekolah is not None:
                update_fields.append("asal_sekolah = ?")
                params.append(asal_sekolah)
            if hadir is not None:
                update_fields.append("hadir = ?")
                params.append(hadir)
            if final is not None:
                update_fields.append("final = ?")
                params.append(final)
            if konsumsi is not None:
                update_fields.append("konsumsi = ?")
                params.append(konsumsi)
            
            # Always update the updated_at timestamp
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            
            if update_fields:
                query = f"UPDATE peserta SET {', '.join(update_fields)} WHERE id = ?"
                params.append(peserta_id)
                
                cursor.execute(query, params)
                conn.commit()
            
            conn.close()
            return True
        except Exception as e:
            print(f"Error updating peserta: {e}")
            return False

    def delete_peserta(self, peserta_id):
        """Menghapus peserta"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM peserta WHERE id = ?', (peserta_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error deleting peserta: {e}")
            return False

    def get_peserta_by_kompetisi(self, jenis_kompetisi):
        """Mendapatkan peserta berdasarkan jenis kompetisi"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, nama, jenis_kompetisi, asal_sekolah, hadir, final, konsumsi, created_at, updated_at
            FROM peserta WHERE jenis_kompetisi = ?
            ORDER BY nama
        ''', (jenis_kompetisi,))
        
        peserta_list = cursor.fetchall()
        conn.close()
        
        formatted_peserta = []
        for peserta in peserta_list:
            formatted_peserta.append({
                'id': peserta[0],
                'nama': peserta[1],
                'jenis_kompetisi': peserta[2],
                'asal_sekolah': peserta[3],
                'hadir': bool(peserta[4]),
                'final': bool(peserta[5]),
                'konsumsi': bool(peserta[6]),
                'created_at': peserta[7],
                'updated_at': peserta[8]
            })
        
        return formatted_peserta

    def get_statistik(self):
        """Mendapatkan statistik peserta"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Total peserta
        cursor.execute('SELECT COUNT(*) FROM peserta')
        total_peserta = cursor.fetchone()[0]
        
        # Peserta hadir
        cursor.execute('SELECT COUNT(*) FROM peserta WHERE hadir = 1')
        peserta_hadir = cursor.fetchone()[0]
        
        # Peserta final
        cursor.execute('SELECT COUNT(*) FROM peserta WHERE final = 1')
        peserta_final = cursor.fetchone()[0]
        
        # Peserta konsumsi
        cursor.execute('SELECT COUNT(*) FROM peserta WHERE konsumsi = 1')
        peserta_konsumsi = cursor.fetchone()[0]
        
        # Statistik per kompetisi
        cursor.execute('''
            SELECT jenis_kompetisi, COUNT(*) 
            FROM peserta 
            GROUP BY jenis_kompetisi
        ''')
        kompetisi_stats = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_peserta': total_peserta,
            'peserta_hadir': peserta_hadir,
            'peserta_final': peserta_final,
            'peserta_konsumsi': peserta_konsumsi,
            'kompetisi_stats': {k[0]: k[1] for k in kompetisi_stats}
        }

    def get_user_by_username(self, username):
        """Mendapatkan user berdasarkan username"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, name, email FROM users WHERE username = ?
        ''', (username,))
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return {
                'id': user[0],
                'username': user[1],
                'name': user[2],
                'email': user[3]
            }
        return None

    def verify_gmsaw_user(self):
        """Verifikasi khusus untuk user gmsaw"""
        return self.verify_user('gmsaw', '12345')