import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.tokens import AccessToken
from django.shortcuts import get_object_or_404
from .models import CategoriaEspecie, Especie, ImagenEspecie, Usuario
from .serializers import CategoriaSerializer, EspecieSerializer, ImagenEspecieSerializer
from usuarios.permissions import EsAdministrador

import uuid
from PIL import Image
from django.core.files.storage import default_storage
from rest_framework.parsers import MultiPartParser

logger = logging.getLogger('seguridad')

ID_ROL_ADMIN = 1

def obtener_usuario_desde_token(request):
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        raw_token = auth_header.split(' ')[1]
        try:
            access_token = AccessToken(raw_token)
            user_id = access_token.get('user_id')
            return Usuario.objects.get(id=user_id)
        except Exception:
            return None
    return None

class Categorias(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [EsAdministrador()]
    
    def get(self, request):
        categorias = CategoriaEspecie.objects.all()
        serializer = CategoriaSerializer(categorias, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request):
        serializer = CategoriaSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request, pk):
        categoria = get_object_or_404(CategoriaEspecie, pk=pk)
        serializer = CategoriaSerializer (categoria, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        categoria = get_object_or_404(CategoriaEspecie, pk=pk)
        categoria.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    

class EspecieListarCrear(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        especies = Especie.objects.all()
        serializer = EspecieSerializer(especies, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request):
        serializer = EspecieSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            usuario = request.user if getattr(request.user, 'is_authenticated', False) else obtener_usuario_desde_token(request)
            if not usuario:
                return Response({'detail': 'No autenticado.'}, status=status.HTTP_401_UNAUTHORIZED)
            serializer.save(usuario=usuario)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class EspecieDetalle(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def _obtener_especie_permitida(self, request, pk, require_ownership=False):
        especie = get_object_or_404(Especie, pk=pk)

        if require_ownership or request.method in ['PUT', 'DELETE']:
            usuario_logueado = (
                request.user
                if hasattr(request, 'user') and request.user.is_authenticated
                else obtener_usuario_desde_token(request)
            )
            ip = request.META.get('REMOTE_ADDR', 'IP desconocida')

            if not usuario_logueado:
                logger.warning(
                    f"Acceso denegado: usuario Anónimo intentó {request.method} "
                    f"sobre ficha especie {pk} ({request.path}) | IP: {ip}"
                )
                raise PermissionDenied("Debe estar autenticado para acceder a esta ficha.")

            es_admin = getattr(usuario_logueado, 'rol_id', None) == ID_ROL_ADMIN or (
                hasattr(usuario_logueado, 'rol') and getattr(usuario_logueado.rol, 'id', None) == ID_ROL_ADMIN
            )
            es_dueno = especie.usuario_id == usuario_logueado.id

            if not (es_admin or es_dueno):
                logger.warning(
                    f"Acceso denegado: usuario {usuario_logueado.id} ({usuario_logueado.email}) intentó "
                    f"{request.method} sobre ficha especie {pk} ({request.path}) | IP: {ip}"
                )
                raise PermissionDenied("Acceso denegado: No tiene permisos para consultar o modificar esta ficha de planta.")

        return especie

    def get(self, request, pk):
        es_edicion = request.query_params.get('es_edicion') == 'true'
        especie = self._obtener_especie_permitida(request, pk, require_ownership=es_edicion)
        serializer = EspecieSerializer(especie)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        especie = self._obtener_especie_permitida(request, pk, require_ownership=True)
        serializer = EspecieSerializer(especie, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        especie = self._obtener_especie_permitida(request, pk, require_ownership=True)
        especie.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ImagenEspecieDetalle(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def _obtener_imagen_permitida(self, request, pk):
        imagen = get_object_or_404(ImagenEspecie, pk=pk)

        usuario_logueado = (
            request.user
            if hasattr(request, 'user') and request.user.is_authenticated
            else obtener_usuario_desde_token(request)
        )

        if not usuario_logueado:
            raise PermissionDenied("Debe estar autenticado para modificar o eliminar esta imagen.")

        es_admin = getattr(usuario_logueado, 'rol_id', None) == ID_ROL_ADMIN or (
            hasattr(usuario_logueado, 'rol') and getattr(usuario_logueado.rol, 'id', None) == ID_ROL_ADMIN
        )
        es_dueno = imagen.especie.usuario_id == usuario_logueado.id

        if not (es_admin or es_dueno):
            ip = request.META.get('REMOTE_ADDR', 'IP desconocida')
            logger.warning(
                f"Acceso denegado: el usuario {usuario_logueado.id} intentó "
                f"{request.method} sobre la imagen {pk} | IP: {ip}"
            )
            raise PermissionDenied("Acceso denegado: Solo el dueño de la especie o un administrador pueden modificar o eliminar esta imagen.")

        return imagen

    def get(self, request, pk):
        imagen = get_object_or_404(ImagenEspecie, pk=pk)
        serializer = ImagenEspecieSerializer(imagen)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        imagen = self._obtener_imagen_permitida(request, pk)
        serializer = ImagenEspecieSerializer(imagen, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        imagen = self._obtener_imagen_permitida(request, pk)
        imagen.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
class SubirImagenEspecie(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    MAX_TAMANO_BYTES = 5 * 1024 * 1024  # 5 MB
    FORMATOS_PERMITIDOS = {
        'JPEG': 'jpg',
        'PNG': 'png',
        'WEBP': 'webp',
    }

    def post(self, request):
        archivo = request.FILES.get('imagen')

        if not archivo:
            return Response(
                {'error': "Debe enviar un archivo en el campo 'imagen'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if archivo.size > self.MAX_TAMANO_BYTES:
            return Response(
                {'error': 'La imagen supera el tamaño máximo permitido de 5 MB.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            img = Image.open(archivo)
            formato = (img.format or '').upper()
            img.verify()
        except Exception:
            return Response(
                {'error': 'El archivo enviado no es una imagen válida o está corrupto.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if formato not in self.FORMATOS_PERMITIDOS:
            return Response(
                {'error': 'Formato no permitido. Solo se aceptan imágenes JPG, PNG o WEBP.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Rebobinar el puntero del archivo tras ejecutar Image.verify()
        archivo.seek(0)

        extension = self.FORMATOS_PERMITIDOS[formato]
        nombre_archivo = f"especies/{uuid.uuid4()}.{extension}"
        ruta_guardada = default_storage.save(nombre_archivo, archivo)

        url_relativa = default_storage.url(ruta_guardada)
        url_completa = request.build_absolute_uri(url_relativa)

        return Response({'url': url_completa}, status=status.HTTP_201_CREATED)


class MisEspeciesListar(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario_logueado = (
            request.user
            if hasattr(request, 'user') and request.user.is_authenticated
            else obtener_usuario_desde_token(request)
        )

        if not usuario_logueado:
            ip = request.META.get('REMOTE_ADDR', 'IP desconocida')
            logger.warning(
                f"Acceso denegado (sin autenticación): usuario Anónimo intentó "
                f"{request.method} sobre {request.path} | IP: {ip}"
            )
            return Response(
                {'detail': 'Debe estar autenticado para consultar sus especies.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        especies = Especie.objects.filter(usuario=usuario_logueado)
        serializer = EspecieSerializer(especies, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

