from django.contrib.auth.hashers import make_password
from django.urls import reverse
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from usuarios.models import Rol, Usuario
from .models import CategoriaEspecie, Especie


class FloraPermisosYFichasTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.rol_admin, _ = Rol.objects.get_or_create(
            id=1, defaults={'nombre_rol': 'Administrador'}
        )
        self.rol_docente, _ = Rol.objects.get_or_create(
            id=2, defaults={'nombre_rol': 'Docente'}
        )

        self.password_admin = 'AdminFlora123!'
        self.password_docente = 'DocenteFlora123!'

        self.admin = Usuario.objects.create(
            nombre='Admin',
            apellido='Flora',
            email='admin.flora@florapp.com',
            contrasena=make_password(self.password_admin),
            rol=self.rol_admin,
        )
        self.docente = Usuario.objects.create(
            nombre='Docente',
            apellido='Flora',
            email='docente.flora@florapp.com',
            contrasena=make_password(self.password_docente),
            rol=self.rol_docente,
        )

        self.categoria = CategoriaEspecie.objects.create(
            categoria='arbol',
            descripcion='Árboles nativos de Córdoba',
        )

        self.especie_del_admin = Especie.objects.create(
            nombre_comun='Algarrobo Blanco',
            nombre_cientifico='Neltuma alba',
            descripcion='Árbol autóctono emblemático de la provincia de Córdoba.',
            categoria=self.categoria,
            usuario=self.admin,
        )
        self.especie_del_docente = Especie.objects.create(
            nombre_comun='Chañar',
            nombre_cientifico='Geoffroea decorticans',
            descripcion='Árbol nativo de corteza verde y fruto comestible.',
            categoria=self.categoria,
            usuario=self.docente,
        )

        self.url_token = reverse('token_obtain_pair')
        self.url_categorias = reverse('categorias-lista')
        self.url_mis_especies = reverse('mis-especies')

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

    def test_endpoints_protegidos_sin_token_retornan_401(self):
        """Peticiones sin token a endpoints protegidos de flora deben devolver 401 Unauthorized."""
        self.client.credentials()

        resp_categoria = self.client.post(
            self.url_categorias,
            {'categoria': 'arbusto', 'descripcion': 'Arbustos nativos'},
            format='json',
        )
        self.assertEqual(resp_categoria.status_code, status.HTTP_401_UNAUTHORIZED)

        resp_mis_especies = self.client.get(self.url_mis_especies)
        self.assertEqual(resp_mis_especies.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_docente_en_endpoint_admin_categorias_retorna_403(self):
        """Un docente no puede crear categorías (endpoint exclusivo de administrador)."""
        self._autenticar(self.token_docente)

        respuesta = self.client.post(
            self.url_categorias,
            {'categoria': 'arbusto', 'descripcion': 'Arbustos nativos'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_en_endpoints_protegidos_retorna_200_y_201(self):
        """Un administrador puede consultar fichas en modo edición (200) y crear categorías (201)."""
        self._autenticar(self.token_admin)

        url_detalle_ajena = reverse('especie-detalle', kwargs={'pk': self.especie_del_docente.pk})
        resp_get = self.client.get(f'{url_detalle_ajena}?es_edicion=true')
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)

        resp_post = self.client.post(
            self.url_categorias,
            {'categoria': 'hierba', 'descripcion': 'Hierbas serranas'},
            format='json',
        )
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)

    def test_docente_no_borra_ni_edita_ficha_ajena_retorna_403(self):
        """Un docente debe recibir 403 Forbidden al intentar borrar o editar una ficha ajena."""
        self._autenticar(self.token_docente)
        url_ficha_admin = reverse('especie-detalle', kwargs={'pk': self.especie_del_admin.pk})

        resp_delete = self.client.delete(url_ficha_admin)
        self.assertEqual(resp_delete.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Especie.objects.filter(pk=self.especie_del_admin.pk).exists())

        resp_put = self.client.put(
            url_ficha_admin,
            {'descripcion': 'Intento de modificación no autorizada'},
            format='json',
        )
        self.assertEqual(resp_put.status_code, status.HTTP_403_FORBIDDEN)

    def test_docente_puede_borrar_su_propia_ficha_retorna_204(self):
        """Un docente sí puede eliminar una ficha de especie creada por él mismo."""
        self._autenticar(self.token_docente)
        url_ficha_propia = reverse('especie-detalle', kwargs={'pk': self.especie_del_docente.pk})

        resp_delete = self.client.delete(url_ficha_propia)
        self.assertEqual(resp_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Especie.objects.filter(pk=self.especie_del_docente.pk).exists())