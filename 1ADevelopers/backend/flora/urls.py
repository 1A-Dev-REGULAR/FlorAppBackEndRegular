from django.urls import path
from .views import Categorias, EspecieListarCrear, EspecieDetalle, ImagenEspecieDetalle, MisEspeciesListar, SubirImagenEspecie

urlpatterns = [
    path('especies/', EspecieListarCrear.as_view(), name='especie-listar-crear'),
    path('especies/mis-especies/', MisEspeciesListar.as_view(), name='mis-especies'),
    path('especies/<int:pk>/', EspecieDetalle.as_view(), name='especie-detalle'),
    path('categorias/', Categorias.as_view(), name='categorias-lista'),
    path('categorias/<int:pk>/', Categorias.as_view(), name='categorias'),
    path('imagenes/subir/', SubirImagenEspecie.as_view(), name='subir-imagen-especie'),
    path('imagenes/<int:pk>/', ImagenEspecieDetalle.as_view(), name='imagen-especie'),
]