import pusher
from flask import Flask, request, jsonify, send_from_directory, redirect
from flask_cors import CORS
from datetime import datetime
import json
import os
import mysql.connector
from mysql.connector import Error
from config import MYSQL_CONFIG, MYSQL_CONFIG_NO_DB, DATABASE_NAME, PUSHER_CONFIG

# Configuración Pusher
pusher_client = pusher.Pusher(**PUSHER_CONFIG)

app = Flask(__name__)
CORS(app)

# Rutas absolutas para frontend y backend
BASE_DIR = os.path.dirname(__file__)
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, '..', 'frontend'))

# Conexión a MySQL
def get_db_connection():
    """Crear conexión a MySQL con la base de datos específica"""
    try:
        config = MYSQL_CONFIG.copy()
        config['database'] = DATABASE_NAME
        connection = mysql.connector.connect(**config)
        return connection
    except Error as e:
        print(f"Error conectando a MySQL: {e}")
        return None

def init_database():
    """Inicializar base de datos y tablas"""
    # Primero conectar sin especificar base de datos para crearla
    try:
        connection = mysql.connector.connect(**MYSQL_CONFIG_NO_DB)
        cursor = connection.cursor()
        
        # Crear base de datos si no existe
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print(f"Base de datos '{DATABASE_NAME}' creada o ya existe")
        
        cursor.close()
        connection.close()
        
    except Error as e:
        print(f"Error creando base de datos: {e}")
        return False
    
    # Ahora conectar a la base de datos específica para crear tablas
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            
            # Crear tabla clients
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id VARCHAR(50) PRIMARY KEY,
                    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    status ENUM('active', 'inactive') DEFAULT 'active'
                )
            """)
            
            # Crear tabla messages
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    client_id VARCHAR(50) NOT NULL,
                    message TEXT NOT NULL,
                    sender ENUM('client', 'admin') NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_read BOOLEAN DEFAULT FALSE,
                    INDEX idx_client_id (client_id),
                    INDEX idx_timestamp (timestamp),
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
                )
            """)
            
            connection.commit()
            print("Tablas creadas correctamente")
            return True
            
        except Error as e:
            print(f"Error creando tablas: {e}")
            return False
        finally:
            cursor.close()
            connection.close()
    
    return False

# Inicializar BD programática al arrancar
init_database()


# Rutas para servir las páginas HTML desde la carpeta frontend
@app.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/chat')
def chat():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/admin')
def admin():
    return send_from_directory(FRONTEND_DIR, 'admin.html')

@app.route('/client/<client_id>')
def client_page(client_id):
    # Página dedicada por cliente: redirige al chat con el ID fijado
    return redirect(f'/chat?client_id={client_id}', code=302)

@app.route('/admin/<client_id>')
def admin_page(client_id):
    # Página del admin enfocada en un cliente específico
    return redirect(f'/admin?client_id={client_id}', code=302)

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})


def execute_sql_file(file_path: str):
    """Ejecuta un archivo SQL (como database.sql) usando la conexión sin DB.
    Soporta líneas con comentarios (-- ...) y separa sentencias por ';'.
    """
    # Resolver ruta relativa al backend si no es absoluta
    if not os.path.isabs(file_path):
        file_path = os.path.join(BASE_DIR, file_path)
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No existe el archivo SQL: {file_path}")

    with open(file_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # Remover comentarios de línea y espacios innecesarios
    lines = []
    for raw in sql_content.splitlines():
        line = raw.strip()
        if not line or line.startswith('--'):
            continue
        lines.append(line)

    # Unir y separar por ';'
    content = '\n'.join(lines)
    statements = [s.strip() for s in content.split(';') if s.strip()]

    connection = None
    try:
        connection = mysql.connector.connect(**MYSQL_CONFIG_NO_DB)
        cursor = connection.cursor()
        for stmt in statements:
            cursor.execute(stmt)
        connection.commit()
    except Error as e:
        raise RuntimeError(f"Error ejecutando script SQL: {e}")
    finally:
        if connection:
            try:
                cursor.close()
                connection.close()
            except Exception:
                pass


# Endpoint: Inicializar BD ejecutando un archivo SQL (database.sql)
@app.route('/api/initdb-from-file', methods=['POST'])
def initdb_from_file():
    data = request.get_json(silent=True) or {}
    file_path = data.get('file_path', 'database.sql')
    confirm = data.get('confirm', False)
    if not confirm:
        return jsonify({'error': "Falta confirmación. Enviar { 'confirm': true }"}), 400
    try:
        # Resolver ruta relativa al backend si no es absoluta
        if not os.path.isabs(file_path):
            file_path = os.path.join(BASE_DIR, file_path)
        execute_sql_file(file_path)
        return jsonify({'success': True, 'file': file_path})
    except FileNotFoundError as e:
        return jsonify({'error': str(e)}), 404
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 500


# Endpoint: Cliente envía mensaje
@app.route('/api/message', methods=['POST'])
def send_message():
    data = request.get_json()
    client_id = data.get('client_id')
    message = data.get('message')
    
    if not client_id or not message:
        return jsonify({'error': 'client_id y message son requeridos'}), 400
    
    connection = get_db_connection()
    if not connection:
        return jsonify({'error': 'Error de conexión a la base de datos'}), 500
    
    try:
        cursor = connection.cursor()
        
        # Verificar si es un cliente nuevo
        cursor.execute("SELECT COUNT(*) FROM clients WHERE id = %s", (client_id,))
        is_new_client = cursor.fetchone()[0] == 0
        
        # Insertar o actualizar cliente
        cursor.execute("""
            INSERT INTO clients (id) VALUES (%s) 
            ON DUPLICATE KEY UPDATE last_activity = CURRENT_TIMESTAMP
        """, (client_id,))
        
        # Insertar mensaje
        cursor.execute("""
            INSERT INTO messages (client_id, message, sender) 
            VALUES (%s, %s, 'client')
        """, (client_id, message))
        
        connection.commit()
        
        # Obtener timestamp del mensaje insertado
        cursor.execute("SELECT timestamp FROM messages WHERE id = LAST_INSERT_ID()")
        timestamp = cursor.fetchone()[0].isoformat()
        
        # Notificar al admin sobre nuevo cliente (si es la primera vez)
        if is_new_client:
            pusher_client.trigger('admin-notify', 'new-client', {
                'client_id': client_id,
                'first_message': message,
                'timestamp': timestamp
            })
        
        # Enviar mensaje al canal del cliente
        pusher_client.trigger(f'client-{client_id}', 'client-message', {
            'message': message,
            'timestamp': timestamp,
            'from': 'client'
        })
        
        return jsonify({'success': True, 'timestamp': timestamp})
        
    except Error as e:
        print(f"Error en send_message: {e}")
        return jsonify({'error': 'Error procesando mensaje'}), 500
    finally:
        cursor.close()
        connection.close()


# Endpoint: Admin responde a cliente
@app.route('/api/reply', methods=['POST'])
def send_reply():
    data = request.get_json()
    client_id = data.get('client_id')
    message = data.get('message')
    
    if not client_id or not message:
        return jsonify({'error': 'client_id y message son requeridos'}), 400
    
    connection = get_db_connection()
    if not connection:
        return jsonify({'error': 'Error de conexión a la base de datos'}), 500
    
    try:
        cursor = connection.cursor()
        
        # Insertar respuesta del admin
        cursor.execute("""
            INSERT INTO messages (client_id, message, sender) 
            VALUES (%s, %s, 'admin')
        """, (client_id, message))
        
        # Actualizar actividad del cliente
        cursor.execute("""
            UPDATE clients SET last_activity = CURRENT_TIMESTAMP 
            WHERE id = %s
        """, (client_id,))
        
        connection.commit()
        
        # Obtener timestamp del mensaje insertado
        cursor.execute("SELECT timestamp FROM messages WHERE id = LAST_INSERT_ID()")
        timestamp = cursor.fetchone()[0].isoformat()
        
        # Enviar respuesta al canal del cliente
        pusher_client.trigger(f'client-{client_id}', 'admin-reply', {
            'message': message,
            'timestamp': timestamp,
            'from': 'admin'
        })
        
        return jsonify({'success': True, 'timestamp': timestamp})
        
    except Error as e:
        print(f"Error en send_reply: {e}")
        return jsonify({'error': 'Error procesando respuesta'}), 500
    finally:
        cursor.close()
        connection.close()


# Endpoint: Obtener historial de mensajes de un cliente
@app.route('/api/messages', methods=['GET'])
def get_messages():
    client_id = request.args.get('client_id')
    
    if not client_id:
        return jsonify({'error': 'client_id es requerido'}), 400
    
    connection = get_db_connection()
    if not connection:
        return jsonify({'error': 'Error de conexión a la base de datos'}), 500
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT message, sender as 'from', timestamp 
            FROM messages 
            WHERE client_id = %s 
            ORDER BY timestamp ASC
        """, (client_id,))
        
        messages = cursor.fetchall()
        
        # Convertir timestamp a string ISO
        for msg in messages:
            msg['timestamp'] = msg['timestamp'].isoformat()
        
        return jsonify({'messages': messages})
        
    except Error as e:
        print(f"Error en get_messages: {e}")
        return jsonify({'error': 'Error obteniendo mensajes'}), 500
    finally:
        cursor.close()
        connection.close()

# Endpoint: Obtener lista de clientes
@app.route('/api/clients', methods=['GET'])
def get_clients():
    connection = get_db_connection()
    if not connection:
        return jsonify({'error': 'Error de conexión a la base de datos'}), 500
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT c.id, c.first_seen, c.last_activity, c.status,
                   COUNT(m.id) as message_count,
                   MAX(m.timestamp) as last_message_time
            FROM clients c
            LEFT JOIN messages m ON c.id = m.client_id
            GROUP BY c.id
            ORDER BY c.last_activity DESC
        """)
        
        clients = cursor.fetchall()
        
        # Convertir timestamps a string ISO
        for client in clients:
            client['first_seen'] = client['first_seen'].isoformat()
            client['last_activity'] = client['last_activity'].isoformat()
            if client['last_message_time']:
                client['last_message_time'] = client['last_message_time'].isoformat()
        
        return jsonify({'clients': clients})
        
    except Error as e:
        print(f"Error en get_clients: {e}")
        return jsonify({'error': 'Error obteniendo clientes'}), 500


# Endpoint: Eliminar un cliente y su historial (ON DELETE CASCADE)
@app.route('/api/client', methods=['DELETE'])
def delete_client():
    client_id = request.args.get('client_id') or (request.get_json() or {}).get('client_id')
    if not client_id:
        return jsonify({'error': 'client_id es requerido'}), 400

    connection = get_db_connection()
    if not connection:
        return jsonify({'error': 'Error de conexión a la base de datos'}), 500

    try:
        cursor = connection.cursor()
        # Comprobar existencia
        cursor.execute("SELECT COUNT(*) FROM clients WHERE id = %s", (client_id,))
        exists = cursor.fetchone()[0] > 0
        if not exists:
            return jsonify({'error': 'Cliente no encontrado'}), 404

        # Eliminar cliente (mensajes se borran por FK ON DELETE CASCADE)
        cursor.execute("DELETE FROM clients WHERE id = %s", (client_id,))
        connection.commit()

        return jsonify({'success': True, 'deleted': client_id})
    except Error as e:
        print(f"Error en delete_client: {e}")
        return jsonify({'error': 'Error eliminando cliente'}), 500
    finally:
        cursor.close()
        connection.close()


if __name__ == '__main__':
    print("Iniciando servidor Flask con MySQL...")
    print("Chat del cliente: http://127.0.0.1:5000/chat")
    print("Panel de admin: http://127.0.0.1:5000/admin")
    # Intentar aplicar el script SQL si existe (implementación completa desde database.sql)
    try:
        db_sql_path = os.path.join(BASE_DIR, 'database.sql')
        if os.path.exists(db_sql_path):
            print("Aplicando database.sql...")
            execute_sql_file(db_sql_path)
            print("database.sql aplicado correctamente")
        else:
            print("database.sql no encontrado; se usará la inicialización programática.")
    except Exception as e:
        print(f"Advertencia: No se pudo aplicar database.sql: {e}")
    app.run(debug=True, host='0.0.0.0', port=5000)

# Servir recursos estáticos de la carpeta frontend (JS, CSS, imágenes, etc.)
@app.route('/<path:filename>')
def serve_frontend_file(filename):
    filepath = os.path.join(FRONTEND_DIR, filename)
    if os.path.isfile(filepath):
        return send_from_directory(FRONTEND_DIR, filename)
    return jsonify({'error': 'Archivo no encontrado'}), 404
