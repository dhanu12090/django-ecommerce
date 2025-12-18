from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponse
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.template.loader import get_template, render_to_string
from xhtml2pdf import pisa
from .models import Category, Product, Cart, CartItem, Order, OrderItem
from io import BytesIO
from .forms import AddToCartForm
from django.core.mail import EmailMessage
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from reportlab.pdfgen import canvas
import tempfile
from django.conf import settings
from reportlab.lib.pagesizes import A4
from django.utils.timezone import localtime
CART_SESSION_ID = 'cart'

# =========================
# Helper functions
# =========================
def _get_cart(request):
    return request.session.get(CART_SESSION_ID, {})

def _save_cart(request, cart):
    request.session[CART_SESSION_ID] = cart
    request.session.modified = True

def _cart_totals(cart):
    total = Decimal('0.00')
    qty = 0
    for pid, info in cart.items():
        total += Decimal(info['price']) * int(info['qty'])
        qty += int(info['qty'])
    return total, qty

# =========================
# AUTH VIEWS
# =========================
def signup_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect('signup')

        User.objects.create_user(username=username, email=email, password=password)
        messages.success(request, "Account created successfully. Please login.")
        return redirect('login')

    return render(request, 'store/signup.html')

def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('home')
        messages.error(request, "Invalid username or password")
        return redirect('login')
    return render(request, 'store/login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

# =========================
# STORE VIEWS
# =========================
def home(request):
    categories = Category.objects.all()
    products = Product.objects.filter(is_active=True)
    _, cart_count = _cart_totals(_get_cart(request))
    return render(request, 'store/home.html', {'categories': categories, 'products': products, 'cart_count': cart_count})

def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = category.products.filter(is_active=True)
    _, cart_count = _cart_totals(_get_cart(request))
    return render(request, 'store/category.html', {'category': category, 'products': products, 'cart_count': cart_count})

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    form = AddToCartForm(initial={'product_id': product.id, 'qty': 1})
    _, cart_count = _cart_totals(_get_cart(request))
    return render(request, 'store/product_detail.html', {'product': product, 'form': form, 'cart_count': cart_count})

@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    form = AddToCartForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'success': False, 'message': 'Invalid data.'})

    pid = str(form.cleaned_data['product_id'])
    qty = int(form.cleaned_data['qty'])
    cart = _get_cart(request)
    existing_qty = cart.get(pid, {}).get('qty', 0)
    new_qty = existing_qty + qty

    if new_qty > product.stock:
        return JsonResponse({'success': False, 'message': f"Only {product.stock} items in stock."})

    cart[pid] = {'name': product.name, 'price': str(product.price), 'qty': new_qty, 'image': product.image.url if product.image else ''}
    _save_cart(request, cart)
    _, cart_count = _cart_totals(cart)

    return JsonResponse({'success': True, 'message': f"{product.name} added to cart", 'cart_count': cart_count})

def view_cart(request):
    cart = _get_cart(request)
    items = []
    total = Decimal('0.00')

    for pid, info in cart.items():
        price = Decimal(info['price'])
        qty = int(info['qty'])
        line_total = price * qty
        total += line_total
        product_obj = Product.objects.filter(pk=pid).first()
        items.append({'product_id': pid, 'name': info['name'], 'price': price, 'qty': qty, 'image': info.get('image', ''), 'line_total': line_total, 'stock': product_obj.stock if product_obj else 0})

    _, cart_count = _cart_totals(cart)
    return render(request, 'store/cart.html', {'items': items, 'total': total, 'cart_count': cart_count})

@require_POST
def ajax_change_qty(request):
    product_id = request.POST.get('product_id')
    action = request.POST.get('action')
    if not product_id or action not in ('inc', 'dec', 'set'):
        return HttpResponseBadRequest("Invalid request")

    cart = _get_cart(request)
    pid = str(product_id)
    product = get_object_or_404(Product, pk=pid)
    current_qty = cart.get(pid, {}).get('qty', 0)

    if action == 'inc':
        new_qty = current_qty + 1
    elif action == 'dec':
        new_qty = max(0, current_qty - 1)
    else:
        new_qty = int(request.POST.get('qty', 0))

    new_qty = min(new_qty, product.stock)

    if new_qty <= 0:
        cart.pop(pid, None)
    else:
        cart[pid] = {'name': product.name, 'price': str(product.price), 'qty': new_qty, 'image': product.image.url if product.image else ''}

    _save_cart(request, cart)
    total, cart_count = _cart_totals(cart)
    line_total = Decimal(cart[pid]['price']) * cart[pid]['qty'] if pid in cart else Decimal('0.00')

    return JsonResponse({'success': True, 'qty': cart.get(pid, {}).get('qty', 0), 'line_total': f"{line_total:.2f}", 'total': f"{total:.2f}", 'cart_count': cart_count})

@require_POST
def remove_item(request, product_id):
    cart = _get_cart(request)
    cart.pop(str(product_id), None)
    _save_cart(request, cart)
    return redirect('cart')

def clear_cart(request):
    _save_cart(request, {})
    return redirect('cart')

@login_required(login_url='login')
def checkout(request):
    cart = _get_cart(request)
    cart_items = []
    total_price = Decimal('0.00')
    for pid, info in cart.items():
        try:
            product = Product.objects.get(pk=pid)
        except Product.DoesNotExist:
            continue
        qty = int(info['qty'])
        line_total = product.price * qty
        cart_items.append({'product': product, 'qty': qty, 'line_total': line_total})
        total_price += line_total

    return render(request, 'store/checkout.html', {'cart_items': cart_items, 'total_price': total_price})

# =========================
# PLACE ORDER
# =========================
@login_required(login_url='login')
def place_order(request):
    cart = _get_cart(request)
    if not cart:
        messages.error(request, "Your cart is empty")
        return redirect("cart")

    total_amount = sum(
        Decimal(item['price']) * int(item['qty'])
        for item in cart.values()
    )

    order = Order.objects.create(
        user_name=request.user.username,
        total_amount=total_amount
    )

    for item in cart.values():
        OrderItem.objects.create(
            order=order,
            product_name=item['name'],
            price=Decimal(item['price']),
            qty=int(item['qty']),
            line_total=Decimal(item['price']) * int(item['qty'])
        )

    # ✅ SEND EMAIL WITH PDF
    email = request.POST.get('email') or request.user.email
    if email:
        try:
            send_invoice_email(order, email)
        except Exception as e:
            messages.warning(
                request,
                "Order placed, but invoice email could not be sent."
            )

    # ✅ Clear cart
    _save_cart(request, {})

    return redirect('order_success', order_id=order.id)

@login_required(login_url='login')
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order_items = order.items.all()
    return render(request, 'order_success.html', {'order': order, 'order_items': order_items})

def generate_bill_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order_items = order.items.all()
    context = {'order': order, 'order_items': order_items, 'date_time': timezone.now()}

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="order_{order.id}.pdf"'

    template = get_template('order_pdf.html')
    html = template.render(context)
    pisa.CreatePDF(html, dest=response)
    return response

def send_invoice_email(order, customer_email):
    if not customer_email:
        return

    # ---------- CREATE PDF FILE ----------
    temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    p = canvas.Canvas(temp_pdf.name, pagesize=A4)
    width, height = A4

    y = height - 40

    # Title
    p.setFont("Helvetica-Bold", 18)
    p.drawCentredString(width / 2, y, "Order Receipt")

    y -= 40
    p.setFont("Helvetica-Bold", 14)
    p.drawCentredString(width / 2, y, "ShopEase")

    # Order Info
    y -= 40
    p.setFont("Helvetica", 11)
    order_date = localtime(order.created_at)

    p.drawString(50, y, f"Order ID: {order.id}")
    y -= 18
    p.drawString(50, y, f"Name: {order.user_name}")
    y -= 18
    p.drawString(50, y, f"Date: {order_date.strftime('%d %b %Y')}")
    y -= 18
    p.drawString(50, y, f"Time: {order_date.strftime('%I:%M %p')}")
    y -= 18
    p.drawString(50, y, f"Total Amount: Rs. {order.total_amount}")

    # Table Header
    y -= 40
    p.setFont("Helvetica-Bold", 11)
    p.drawString(50, y, "Product")
    p.drawString(350, y, "Qty")
    p.drawString(420, y, "Price")

    y -= 10
    p.line(50, y, width - 50, y)

    # Items
    y -= 20
    p.setFont("Helvetica", 11)
    for item in order.items.all():
        p.drawString(50, y, item.product_name)
        p.drawString(360, y, str(item.qty))
        p.drawString(420, y, f"Rs. {item.line_total}")
        y -= 18

        if y < 100:
            p.showPage()
            p.setFont("Helvetica", 11)
            y = height - 50

    # Grand Total
    y -= 20
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, f"Grand Total: Rs. {order.total_amount}")

    # Footer
    y -= 40
    p.setFont("Helvetica", 11)
    p.drawString(50, y, "Thank you for shopping with us!")
    y -= 16
    p.drawString(50, y, "This is a computer-generated receipt.")

    p.showPage()
    p.save()

    # ---------- SEND EMAIL (WORKING METHOD) ----------
    msg = MIMEMultipart()
    msg['From'] = settings.EMAIL_HOST_USER
    msg['To'] = customer_email
    msg['Subject'] = f'Invoice for Order #{order.id}'

    with open(temp_pdf.name, 'rb') as f:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename="invoice_{order.id}.pdf"'
        )
        msg.attach(part)

    server = smtplib.SMTP(settings.EMAIL_HOST, settings.EMAIL_PORT)
    server.starttls()
    server.login(settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD)
    server.send_message(msg)
    server.quit()