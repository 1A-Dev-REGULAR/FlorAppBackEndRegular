from django.contrib.auth.hashers import check_password, make_password
from django.urls import reverse
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Rol, Usuario


class UsuariosSeguridadYRolesTests(APITestCase):
    def setUp(self):
        cache.clear()
        # Roles base con IDs explícitos requeridos por las reglas del backend (1=Admin, 2=Docente)
        self.rol_admin, _ = Rol.objects.get_or_create(
            id=1, defaults={'nombre_rol': 'Administrador'}
        )
        self.rol_docente, _ = Rol.objects.get_or_create(
            id=2, defaults={'nombre_rol': 'Docente'}
        )

        self.password_admin = 'AdminTest123!'
        self.password_docente = 'DocenteTest123!'

        self.admin = Usuario.objects.create(
            nombre='Admin',
            apellido='Prueba',
            email='admin.test@florapp.com',
            contrasena=make_password(self.password_admin),
            rol=self.rol_admin,
        )
        self.docente = Usuario.objects.create(
            nombre='Docente',
            apellido='Prueba',
            email='docente.test@florapp.com',
            contrasena=make_password(self.password_docente),
            rol=self.rol_docente,
        )

        self.url_token = reverse('token_obtain_pair')
        self.url_usuarios = reverse('usuario-listar')
        self.url_roles = reverse('rol-listar-crear')

        self.token_admin = self._obtener_token(self.admin.email, self.password_admin)
        self.token_docente = self._obtener_token(self.docente.email, self.password_docente)

    def _obtener_token(self, email, password):
        respuesta = self.client.post(
            self.url_token,
            {'email': email, 'password': password},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        return respuesta.data['access']

    def _autenticar(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_sin_token_retorna_401(self):
        """Una petición sin token JWT a endpoints protegidos debe devolver 401 Unauthorized."""
        self.client.credentials()

        resp_usuarios = self.client.get(self.url_usuarios)
        self.assertEqual(resp_usuarios.status_code, status.HTTP_401_UNAUTHORIZED)

        resp_roles = self.client.get(self.url_roles)
        self.assertEqual(resp_roles.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_docente_en_endpoint_admin_retorna_403(self):
        """Un usuario con rol Docente (2) debe recibir 403 Forbidden en endpoints de administrador."""
        self._autenticar(self.token_docente)

        resp_usuarios = self.client.get(self.url_usuarios)
        self.assertEqual(resp_usuarios.status_code, status.HTTP_403_FORBIDDEN)

        resp_roles = self.client.get(self.url_roles)
        self.assertEqual(resp_roles.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_en_endpoint_admin_retorna_200(self):
        """Un usuario con rol Administrador (1) debe recibir 200 OK en endpoints administrativos."""
        self._autenticar(self.token_admin)

        resp_usuarios = self.client.get(self.url_usuarios)
        self.assertEqual(resp_usuarios.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(resp_usuarios.data), 2)

        resp_roles = self.client.get(self.url_roles)
        self.assertEqual(resp_roles.status_code, status.HTTP_200_OK)

    def test_usuario_creado_por_admin_tiene_hash_y_login_ok(self):
        """CP-04: Usuario creado por admin guarda contraseña hasheada y puede iniciar sesión."""
        self._autenticar(self.token_admin)
        password_plana = 'NuevoDocente2026!'
        payload = {
            'nombre': 'Laura',
            'apellido': 'Gómez',
            'email': 'laura.docente@florapp.com',
            'contrasena': password_plana,
            'rol': self.rol_docente.id,
        }

        resp_creacion = self.client.post(self.url_usuarios, payload, format='json')
        self.assertEqual(resp_creacion.status_code, status.HTTP_201_CREATED)

        usuario_creado = Usuario.objects.get(email='laura.docente@florapp.com')
        self.assertEqual(usuario_creado.rol_id, self.rol_docente.id)
        self.assertNotEqual(usuario_creado.contrasena, password_plana)
        self.assertTrue(usuario_creado.contrasena.startswith('pbkdf2_sha256$'))
        self.assertTrue(check_password(password_plana, usuario_creado.contrasena))

        # Verificar que el usuario recién creado puede iniciar sesión en /api/token/
        self.client.credentials()
        resp_login = self.client.post(
            self.url_token,
            {'email': 'laura.docente@florapp.com', 'password': password_plana},
            format='json',
        )
        self.assertEqual(resp_login.status_code, status.HTTP_200_OK)
        self.assertIn('access', resp_login.data)
        self.assertIn('refresh', resp_login.data)
        self.assertEqual(resp_login.data['user']['rol'], self.rol_docente.id)