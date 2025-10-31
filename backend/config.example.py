# Copia este archivo a config.py y rellena tus credenciales reales.

# Configuración MySQL (sin base de datos)
MYSQL_CONFIG_NO_DB = {
    'host': '127.0.0.1',
    'user': 'tu_usuario',
    'password': 'tu_contraseña',
    'port': 3306,
}

# Configuración MySQL (con base de datos)
MYSQL_CONFIG = {
    'host': '127.0.0.1',
    'user': 'tu_usuario',
    'password': 'tu_contraseña',
    'port': 3306,
    # 'database': se establece dinámicamente
}

DATABASE_NAME = 'chatbot_db'

# Configuración de Pusher
PUSHER_CONFIG = {
    'app_id': 'TU_APP_ID',
    'key': 'TU_KEY',
    'secret': 'TU_SECRET',
    'cluster': 'us2',
    'ssl': True,
}
