from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),  # Home page
    path('category/<slug:slug>/', views.category_view, name='category'),  # Category page
    path('product/<int:pk>/', views.product_detail, name='product_detail'),  # Product detail page
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),  # Add to cart
    path('cart/', views.cart_view, name='cart'),  # Cart page
    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),
    path('order-success/', views.order_success, name='order_success'),

]
