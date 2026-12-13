# FLORAPP - Backend

### API REST de FlorApp Móvil: concientización sobre la flora autóctona de Córdoba

API REST en **Django REST Framework** que da servicio a la aplicación Android [FlorApp Móvil](https://github.com/1A-Dev-REGULAR/FlorAppMovilRegular): catálogo de especies, categorías, imágenes, usuarios con roles y formulario de contacto.

---

## Descripción

FLORAPP busca fomentar la concientización ambiental a través del aprendizaje lúdico, con fichas visuales sobre la flora autóctona de Córdoba orientadas a niños y jóvenes.

Este repositorio contiene el servidor. La aplicación móvil lo consume mediante endpoints JSON autenticados con **JWT**.

---

## Integrantes

| Apellido    | Nombre           | Rol          |
| ----------- | ---------------- | ------------ |
| Balbastro   | Carlos Eduardo   | Team Dev     |
| Bosque      | Ruben Darío      | Team Dev     |
| Fernández   | Kiara            | Scrum Master |
| Heredia     | Eric Víctor Hugo | Team Dev     |

Participaron en los Sprints 1 y 2: **Ignacio Martín Bentivoglio** y **María Florencia Lorenzati**.

---

## Tecnologías utilizadas

| Componente | Tecnología |
| ---------- | ---------- |
| Framework | Django 4.2 + Django REST Framework 3.17 |
| Autenticación | JWT con djangorestframework-simplejwt 5.5 |
| Imágenes | Pillow (validación de las fotos subidas) |
| Base de datos | MySQL en desarrollo local, SQLite en el servidor publicado |
| Servidor publicado | PythonAnywhere: [https://carlosb.pythonanywhere.com.pythonanywhere.com](https://carlosb.pythonanywhere.com/api/flora/categorias/) |

---

## Instalación y configuración (local)

### 1. Clonar el repositorio

```bash
git clone https://github.com/examen-final-aplicaciones-moviles/examen-final-backend.git
cd examen-final-backend/1ADevelopers/backend
```

### 2. Entorno virtual y dependencias

```bash
# Crear entorno virtual
python -m venv env

# Activar entorno virtual
# En Windows:
env\Scripts\activate
# En Linux/macOS:
source env/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### 3. Archivo `.env`

Crear el archivo `.env` en la carpeta `1ADevelopers/backend`, copiando el contenido de `.env_modelo` y reemplazando los valores de ejemplo por los reales. El archivo `.env` no se sube al repositorio.

| Variable | Qué es |
| -------- | ------ |
| `DB_ENGINE` | `mysql` (local) o `sqlite` (servidor) |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Datos de conexión a MySQL (no se usan con `sqlite`) |
| `SECRET_KEY` | Clave secreta de Django |
| `JWT_SECRET` | Clave con la que se firman los tokens JWT (distinta de `SECRET_KEY`) |
| `DEBUG` | `True` en desarrollo, `False` en el servidor |
| `ALLOWED_HOSTS` | Direcciones desde las que se acepta el servidor, separadas por comas. Para probar desde un celular, incluir la IP de la PC |

Para generar claves seguras para `SECRET_KEY` y `JWT_SECRET`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 4. Base de datos y datos de ejemplo

```bash
python manage.py migrate
python manage.py loaddata categorias.json
python manage.py loaddata usuarios.json
python manage.py loaddata especies.json
```

Con los fixtures se crean 5 fichas y 2 usuarios de ejemplo:

| Rol | Email | Contraseña |
| --- | ----- | ---------- |
| Administrador | admin@gmail.com | 123456 |
| Docente | profe@gmail.com | 123456 |

> **Importante:** estas credenciales son **solo para la base local** de desarrollo. En el servidor publicado las contraseñas son otras y no se publican en el repositorio: se entregan al docente por un medio privado.

### 5. Ejecutar el servidor

```bash
python manage.py runserver 0.0.0.0:8000
```

Acceder en: [http://127.0.0.1:8000/api/flora/categorias/](http://127.0.0.1:8000/api/flora/categorias/)

`0.0.0.0` permite que el emulador o un celular en la misma red Wi-Fi lleguen al servidor.

---

## Endpoints disponibles

### Usuarios y autenticación

| Método | Endpoint | Acceso | Descripción |
| ------ | -------- | ------ | ----------- |
| POST | `/api/token/` | Público (máximo 5 intentos por minuto) | Inicio de sesión con `email` y `password`. Devuelve `access`, `refresh` y los datos del usuario |
| POST | `/api/token/refresh/` | Público | Renueva el token de acceso |
| POST | `/api/usuarios/` | Público | Registro de docentes |
| GET | `/api/usuarios/` | Administrador | Listado de usuarios |
| GET, PUT, DELETE | `/api/usuarios/<id>/` | Autenticado (el propio usuario o un administrador) | Detalle, edición y baja de un usuario |
| GET, POST | `/api/roles/` | Administrador | Listado y alta de roles |
| GET, PUT, DELETE | `/api/roles/<id>/` | Administrador | Detalle, edición y baja de un rol |

### Flora

| Método | Endpoint | Acceso | Descripción |
| ------ | -------- | ------ | ----------- |
| GET | `/api/flora/especies/` | Público | Catálogo de especies |
| POST | `/api/flora/especies/` | Autenticado | Alta de una ficha |
| GET | `/api/flora/especies/<id>/` | Público | Detalle de una ficha |
| PUT, DELETE | `/api/flora/especies/<id>/` | Dueño de la ficha o administrador | Edición y baja de una ficha |
| GET | `/api/flora/especies/mis-especies/` | Autenticado | Fichas del usuario logueado |
| GET | `/api/flora/categorias/` | Público | Listado de categorías |
| POST, PUT, DELETE | `/api/flora/categorias/` y `/api/flora/categorias/<id>/` | Administrador | ABM de categorías |
| POST | `/api/flora/imagenes/subir/` | Autenticado | Subida de una foto (multipart, campo `imagen`). Devuelve `{"url": "..."}` |
| GET | `/api/flora/imagenes/<id>/` | Público | Detalle de una imagen |
| PUT, DELETE | `/api/flora/imagenes/<id>/` | Autenticado | Edición y baja de una imagen |

### Interacciones (contacto)

| Método | Endpoint | Acceso | Descripción |
| ------ | -------- | ------ | ----------- |
| POST | `/api/interacciones/` | Público | Envío del formulario de contacto |
| GET | `/api/interacciones/` | Administrador | Listado de consultas |
| GET, PUT, DELETE | `/api/interacciones/<id>/` | Administrador | Detalle, edición y baja de una consulta |
| PATCH | `/api/interacciones/<id>/marcar-leido/` | Administrador | Marca una consulta como leída |
| PATCH | `/api/interacciones/<id>/marcar-respondido/` | Administrador | Marca una consulta como respondida |

---

## Seguridad

* **Contraseñas hasheadas** con PBKDF2 (`make_password`), al crear y al editar usuarios.
* **Tokens JWT** firmados con una clave propia (`JWT_SECRET`), separada de la `SECRET_KEY` de Django.
* **Roles:** los permisos se controlan en el servidor (administrador, docente y dueño de la ficha). Un docente recibe 403 si intenta modificar una ficha ajena.
* **Registro de seguridad:** los accesos denegados se registran en `security.log`.
* **Límite de intentos de login:** 5 por minuto por cliente; al superarlo se responde 429. Detrás del balanceador de PythonAnywhere se usa la IP que agrega el balanceador (`NUM_PROXIES`), para que no se pueda saltar el límite cambiando el header `X-Forwarded-For`.
* **Subida de imágenes:** máximo 5 MB, solo JPG, PNG o WEBP, verificadas con Pillow. Se guardan con un nombre aleatorio (UUID) en `media/especies/`.
* **Configuración del servidor:** `DEBUG=False`, HTTPS obligatorio y secretos solo en el `.env`.

---

## Pruebas

**Tests automáticos** (roles, permisos y seguridad):

```bash
python manage.py test usuarios flora
```

Para correrlos sin MySQL, usar SQLite solo para ese comando:

```bash
# Windows (CMD)
set DB_ENGINE=sqlite
python manage.py test usuarios flora

# Linux/macOS o Git Bash
DB_ENGINE=sqlite python manage.py test usuarios flora
```

**Colección de Postman** con pruebas negativas (401, 403 y 429): carpeta `moduloweb/postman/`. El entorno no incluye contraseñas: se cargan como variables secretas en Postman.

---

## Despliegue en PythonAnywhere

El servidor publicado corre en PythonAnywhere con SQLite. Para actualizarlo después de cada merge a la rama desplegada:

```bash
workon florapp-venv
cd ~/FlorAppBackEndRegular
git pull
cd 1ADevelopers/backend
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Después, en la pestaña **Web**, tocar **Reload**. En la misma pestaña están configurados los archivos estáticos (`/static/` → `staticfiles`) y las fotos subidas (`/media/` → `media`).

---

## Limitaciones conocidas

* Si se borra una ficha o se quita una foto de una ficha ya guardada, el archivo de la foto queda en `media/especies/`.
* `security.log` registra la IP del balanceador de PythonAnywhere y no la del cliente (`REMOTE_ADDR`).

---

## Requerimientos

### Funcionales

| ID   | Descripción |
| ---- | ----------- |
| RF01 | El sistema debe permitir al administrador o docente iniciar sesión con un correo electrónico válido y una contraseña. |
| RF02 | El sistema debe permitir el registro de docentes. |
| RF03 | El sistema debe ofrecer un catálogo público de especies, filtrable por categoría. |
| RF04 | El sistema debe permitir al docente crear, modificar y eliminar sus propias fichas. |
| RF05 | El sistema debe permitir al administrador gestionar todas las fichas, las categorías y los usuarios. |
| RF06 | El sistema debe permitir subir fotos de las especies. |
| RF07 | El sistema debe permitir a cualquier usuario enviar consultas mediante un formulario de contacto. |

### No funcionales

| ID    | Descripción |
| ----- | ----------- |
| RNF01 | Las contraseñas deben almacenarse hasheadas. |
| RNF02 | Los endpoints de gestión deben exigir autenticación con JWT y validar el rol en el servidor. |
| RNF03 | El sistema debe limitar los intentos de inicio de sesión para dificultar ataques de fuerza bruta. |
| RNF04 | El servidor publicado debe funcionar solo con HTTPS y sin modo de depuración. |
| RNF05 | El sistema no debe solicitar ni almacenar datos personales de los visitantes fuera del formulario de contacto. |

---

> Proyecto académico — Instituto Superior Politécnico Córdoba (ISPC) — Cohorte 2026
