from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('category/<slug:slug>/', views.category_detail, name='category'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),

    # cart/session-based
    path('cart/', views.view_cart, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),  # ajax POST
    path('cart/change-qty/', views.ajax_change_qty, name='ajax_change_qty'),    # ajax POST
    path('cart/remove/<int:product_id>/', views.remove_item, name='remove_item'),
    path('cart/clear/', views.clear_cart, name='clear_cart'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),

    # checkout/order
    path('checkout/', views.checkout, name='checkout'),
   path('place-order/', views.place_order, name='place_order'),
   path('order-success/<int:order_id>/', views.order_success, name='order_success'),


    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('order/<int:order_id>/pdf/', views.generate_bill_pdf, name='generate_bill_pdf'),
]

