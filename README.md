Proyecto: LuisBot (Frontend + Backend)

Descripción
- Chatbot con clientes y panel de administración en tiempo real.
- Backend: Flask + MySQL + Pusher.
- Frontend: páginas estáticas (index.html y admin.html) servidas por Flask.

Características
- Cada cliente tiene su canal propio en Pusher: client-{client_id}.
- Admin gestiona conversaciones en paralelo sin cruces.
- Historial persistente en MySQL (tabla messages) vinculado a cada cliente (tabla clients).
- Botón para aplicar database.sql desde el panel del admin.
- Posibilidad de eliminar clientes y su historial desde la UI.

Estructura del repositorio
- backend/
  - index.py: servidor Flask y API.
  - config.py: configuración de MySQL y Pusher (no subir secretos públicos).
  - config.example.py: plantilla de configuración (rellenar y copiar a config.py).
  - database.sql: script de DB (crea BD y tablas si no existen).
- frontend/
  - index.html: página del cliente.
  - admin.html: panel del administrador.
- requirements.txt: dependencias Python.
- .gitignore: archivos a ignorar.

Requisitos
- Python 3.10+ (recomendado)
- MySQL Server (usuario con permisos para crear BD/tablas)
- Cuenta de Pusher (app_id, key, secret, cluster)

Instalación
1) Crear y activar entorno virtual (opcional pero recomendado)
   - Windows PowerShell:
     python -m venv .venv
     .venv\\Scripts\\Activate.ps1

2) Instalar dependencias
   pip install -r requirements.txt

3) Configurar credenciales en config.py
   - Copiar config.example.py a config.py
   - Rellenar valores de MySQL y Pusher.

4) Base de datos
   - Opción A (automática): Al iniciar index.py, si existe database.sql, se aplicará automáticamente.
   - Opción B (manual desde admin): Botón “Aplicar database.sql” en el panel del admin.
   - Opción C (CLI MySQL): mysql -u USUARIO -p < database.sql

Ejecución
python backend/index.py

Rutas principales
- Cliente (ID fijado): /client/<client_id> -> redirige a /chat?client_id=<id>
- Admin: /admin
- Admin (enfocado en cliente): /admin/<client_id>
- Salud: /health

API
- POST /api/message
  Body: { client_id, message }
  Inserta mensaje del cliente, actualiza actividad, emite evento a Pusher.

- POST /api/reply
  Body: { client_id, message }
  Inserta respuesta del admin, actualiza actividad, emite evento a Pusher.

- GET /api/messages?client_id=ID
  Devuelve historial (message, from, timestamp).

- GET /api/clients
  Devuelve clientes con métricas: first_seen, last_activity, message_count, last_message_time.

- DELETE /api/client?client_id=ID
  Elimina el cliente y su historial (ON DELETE CASCADE).

- POST /api/initdb-from-file
  Body: { confirm: true, file_path?: 'database.sql' }
  Aplica el script SQL del proyecto.

Notas de seguridad
- No subas config.py con claves reales a un repos público.
- Usa config.example.py y mantén tus credenciales localmente.

Subir a GitHub (ejemplo)
1) Inicializa el repo:
   git init
   git branch -M main
2) Añade archivos y haz commit:
   git add .
   git commit -m "Inicial: backend Flask + frontend, DB y configuración"
3) Crea el repositorio en GitHub (web) y copia la URL remota.
4) Añade el remoto y sube:
   git remote add origin https://github.com/<tu_usuario>/luisbot.git
   git push -u origin main

Licencia
- Añade una licencia (por ejemplo MIT) si planeas publicar el código. 
