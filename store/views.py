from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from .models import Category, Product


# Home page
def home(request):
    categories = Category.objects.all()
    products = Product.objects.all()

    cart = request.session.get('cart', {})
    cart_count = sum(item['qty'] for item in cart.values())

    return render(request, 'store/home.html', {
        'categories': categories,
        'products': products,
        'cart_count': cart_count,
    })


# Category page
def category_view(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(category=category)

    cart = request.session.get('cart', {})
    cart_count = sum(item['qty'] for item in cart.values())

    return render(request, 'store/category.html', {
        'category': category,
        'products': products,
        'cart_count': cart_count,
    })


# Product detail
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    cart = request.session.get('cart', {})
    cart_count = sum(item['qty'] for item in cart.values())

    return render(request, 'store/product_detail.html', {
        'product': product,
        'cart_count': cart_count,
    })


# Add to cart
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = request.session.get('cart', {})
    product_id = str(product_id)

    if product_id in cart:
        cart[product_id]['qty'] += 1
    else:
        cart[product_id] = {
            'name': product.name,
            'price': float(product.price),  # store as float
            'qty': 1,
        }

    request.session['cart'] = cart
    request.session.modified = True

    messages.success(request, f"{product.name} added to cart successfully!")
    return redirect(request.META.get('HTTP_REFERER', 'home'))


# Cart page (AJAX + normal view)
def cart_view(request):
    cart = request.session.get('cart', {})

    # AJAX request for update/remove
    if request.method == "POST":
        action = request.POST.get('action')
        product_id = str(request.POST.get('product_id'))

        if product_id in cart:

            # Remove one quantity
            if action == "remove":
                cart[product_id]['qty'] -= 1
                if cart[product_id]['qty'] <= 0:
                    del cart[product_id]

            # Update to specific quantity
            elif action == "update":
                qty = int(request.POST.get('qty', 1))
                if qty > 0:
                    cart[product_id]['qty'] = qty
                else:
                    del cart[product_id]

        # Recalculate total price
        total_price = 0
        for item in cart.values():
            item['subtotal'] = item['price'] * item['qty']
            total_price += item['subtotal']

        request.session['cart'] = cart
        request.session.modified = True

        return JsonResponse({
            'success': True,
            'cart': cart,
            'total_price': total_price,
        })

    # Normal cart page
    total_price = 0
    for item in cart.values():
        item['subtotal'] = item['price'] * item['qty']
        total_price += item['subtotal']

    return render(request, 'cart.html', {
        'cart': cart,
        'total_price': total_price,
    })


# Checkout page
def checkout(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = 0

    for product_id, item_data in cart.items():
        product = Product.objects.get(id=product_id)
        qty = item_data.get("qty", 1)

        # Using float(product.price) to match float stored in cart
        item_total = float(product.price) * qty

        cart_items.append({
            'product': product,
            'qty': qty,
            'item_total': item_total,
        })

        total_price += item_total

    return render(request, "checkout.html", {
        'cart_items': cart_items,
        'total_price': total_price,
    })
def place_order(request):
    cart = request.session.get('cart', {})

    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect('cart')

    # Clear the cart
    request.session['cart'] = {}
    messages.success(request, "Your order has been placed successfully!")

    return redirect('order_success')


def order_success(request):
    return render(request, 'order_success.html')
