from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from .models import Payment
from .mpesa_utils import trigger_stk_push
from .sms_utils import send_sms
import json

# --- Authentication ---
def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def landing_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')

def is_attendant(user):
    return user.is_staff or user.groups.filter(name='Attendant').exists()

# --- Customer ---
# --- Customer ---
@login_required
def dashboard(request):
    user_payments = Payment.objects.filter(user=request.user).order_by('-transaction_date')
    
    # Get Loyalty Points
    from .models import LoyaltyPoints
    loyalty, created = LoyaltyPoints.objects.get_or_create(user=request.user)
    
    # Get Loyalty Points
    from .models import LoyaltyPoints
    loyalty, created = LoyaltyPoints.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # ... (Same POST logic) ...
        try:
            litres = int(request.POST.get('litres'))
            phone = request.POST.get('phone')
            # Price calculation: 1 litre = 2 KES
            amount = litres * 2
            
            # Create Pending Payment
            payment = Payment.objects.create(
                user=request.user,
                phone_number=phone,
                amount=amount,
                litres=litres,
                status='Pending'
            )
            
            # Trigger M-Pesa
            response = trigger_stk_push(phone, amount, str(payment.id))
            
            if response and not response.get('error') and response.get('ResponseCode') == '0':
                payment.checkout_request_id = response.get('CheckoutRequestID')
                payment.save()
                messages.success(request, f"STK Push sent to {phone}. Please enter PIN.")
            else:
                error_msg = response.get('error') or response.get('errorMessage') if response else "Unknown Error"
                payment.status = 'Failed'
                payment.save()
                messages.error(request, f"M-Pesa Error: {error_msg}")
                
        except ValueError:
            messages.error(request, "Invalid litres input")
            
    return render(request, 'payments/dashboard.html', {'payments': user_payments, 'loyalty_points': loyalty.points})

# ... (Simulate Payment & Callback - Unchanged) ...

# --- Attendant ---
@login_required
@user_passes_test(is_attendant)
def attendant_dashboard(request):
    from .models import Tank
    payments = Payment.objects.filter(status='Completed', is_released=False).order_by('-transaction_date')
    tank = Tank.objects.first()
    if not tank:
        tank = Tank.objects.create(capacity=10000, current_level=10000)
        
    return render(request, 'payments/attendant_dashboard.html', {'payments': payments, 'tank': tank})

# ... (Release Water - Unchanged) ...

# --- Admin ---
@login_required
@user_passes_test(lambda u: u.is_superuser)
def admin_dashboard(request):
    from django.db.models import Sum
    from django.utils import timezone
    from .models import Expense
    import datetime
    
    # Handle Add Expense
    if request.method == 'POST' and 'add_expense' in request.POST:
        category = request.POST.get('category')
        amount = request.POST.get('amount')
        desc = request.POST.get('description')
        Expense.objects.create(category=category, amount=amount, description=desc)
        messages.success(request, "Expense added successfully.")
        return redirect('admin_dashboard')

    total_sales = Payment.objects.filter(status='Completed').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expenses = Expense.objects.aggregate(Sum('amount'))['amount__sum'] or 0
    net_profit = total_sales - total_expenses
    
    total_payments = Payment.objects.count()
    
    # Simple Chart Data (Last 7 Days)
    today = timezone.now().date()
    days = [today - datetime.timedelta(days=i) for i in range(6, -1, -1)]
    labels = [d.strftime("%a") for d in days]
    data = []
    
    for d in days:
        sales = Payment.objects.filter(
            status='Completed', 
            transaction_date__date=d
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        data.append(float(sales))
        
    context = {
        'total_sales': total_sales,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'total_payments': total_payments,
        'chart_labels': labels,
        'chart_data': data,
        'recent_payments': Payment.objects.all().order_by('-transaction_date')[:10],
        'expenses': Expense.objects.all().order_by('-date_added')[:5]
    }
    return render(request, 'payments/admin_dashboard.html', context)

@login_required
def simulate_payment(request, payment_id):
    payment = get_object_or_404(Payment, id=payment_id, user=request.user)
    if payment.status == 'Pending':
        from datetime import datetime
        payment.status = 'Completed'
        payment.mpesa_receipt = f"MPESA_{int(datetime.now().timestamp())}"
        payment.save()
        send_sms(payment.phone_number, f"Payment Confirmed: {payment.amount} KES. Receipt: {payment.mpesa_receipt}")
        messages.success(request, "Payment Simulated Successfully!")
    return redirect('dashboard')

# --- M-Pesa Callback ---
@csrf_exempt
def mpesa_callback(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            stk_callback = data.get('Body', {}).get('stkCallback', {})
            result_code = stk_callback.get('ResultCode')
            checkout_request_id = stk_callback.get('CheckoutRequestID')
            
            payment = Payment.objects.filter(checkout_request_id=checkout_request_id).first()
            
            if payment:
                if result_code == 0:
                    payment.status = 'Completed'
                    # Extract receipt number if needed
                    meta_data = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                    for item in meta_data:
                        if item.get('Name') == 'MpesaReceiptNumber':
                            payment.mpesa_receipt = item.get('Value')
                    
                    # Send SMS
                    send_sms(payment.phone_number, f"Payment Confirmed: {payment.amount} KES. Receipt: {payment.mpesa_receipt}")
                else:
                    payment.status = 'Failed'
                payment.save()
                
            return JsonResponse({'status': 'ok'})
        except Exception as e:
            print(f"Callback Error: {e}")
            return JsonResponse({'status': 'error'}, status=400)
    return JsonResponse({'status': 'error'}, status=400)

# --- Attendant ---
@login_required
@user_passes_test(is_attendant)
def attendant_dashboard(request):
    # Show Completed but NOT released payments
    from .models import Tank
    payments = Payment.objects.filter(status='Completed', is_released=False).order_by('-transaction_date')
    
    tank = Tank.objects.first()
    if not tank:
        tank = Tank.objects.create(capacity=10000, current_level=10000)
        
    return render(request, 'payments/attendant_dashboard.html', {'payments': payments, 'tank': tank})

@login_required
@user_passes_test(is_attendant)
def release_water(request, payment_id):
    if request.method == 'POST':
        payment = get_object_or_404(Payment, id=payment_id)
        if payment.status == 'Completed' and not payment.is_released:
            from .models import Tank, LoyaltyPoints
            
            # Inventory Check
            tank = Tank.objects.first()
            if not tank:
                tank = Tank.objects.create(capacity=10000, current_level=10000)
            
            if tank.current_level >= payment.litres:
                tank.current_level -= payment.litres
                tank.save()
                
                payment.is_released = True
                payment.save()
                
                # Award Loyalty Points (1 Litre = 1 Point)
                points, created = LoyaltyPoints.objects.get_or_create(user=payment.user)
                points.points += payment.litres
                points.save()
                
                # Send SMS
                send_sms(payment.phone_number, f"Water Released: {payment.litres}L. Enjoy! Tank Bal: {tank.current_level}L")
                
                messages.success(request, f"Water released! {payment.litres}L deducted. {payment.litres} Points awarded.")
            else:
                messages.error(request, f"Not enough water in Tank! (Current: {tank.current_level}L)")
        else:
            messages.error(request, "Payment invalid or already released.")
    return redirect('attendant_dashboard')

# --- Admin ---
@login_required
@user_passes_test(lambda u: u.is_superuser)
def admin_dashboard(request):
    from django.db.models import Sum
    from django.utils import timezone
    from .models import Expense
    import datetime
    
    # Handle Add Expense
    if request.method == 'POST' and 'add_expense' in request.POST:
        category = request.POST.get('category')
        amount = request.POST.get('amount')
        desc = request.POST.get('description')
        Expense.objects.create(category=category, amount=amount, description=desc)
        messages.success(request, "Expense added successfully.")
        return redirect('admin_dashboard')
    
    total_sales = Payment.objects.filter(status='Completed').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expenses = Expense.objects.aggregate(Sum('amount'))['amount__sum'] or 0
    net_profit = total_sales - total_expenses
    
    total_payments = Payment.objects.count()
    
    # Simple Chart Data (Last 7 Days)
    today = timezone.now().date()
    days = [today - datetime.timedelta(days=i) for i in range(6, -1, -1)]
    labels = [d.strftime("%a") for d in days]
    data = []
    
    for d in days:
        sales = Payment.objects.filter(
            status='Completed', 
            transaction_date__date=d
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        data.append(float(sales))
        
    context = {
        'total_sales': total_sales,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'total_payments': total_payments,
        'chart_labels': labels,
        'chart_data': data,
        'recent_payments': Payment.objects.all().order_by('-transaction_date')[:10],
        'expenses': Expense.objects.all().order_by('-date_added')[:5]
    }
    return render(request, 'payments/admin_dashboard.html', context)
@login_required
@user_passes_test(lambda u: u.is_superuser)
def admin_report(request):
    payments = Payment.objects.all().order_by('-transaction_date')
    return render(request, 'payments/report.html', {'payments': payments})

@login_required
@user_passes_test(lambda u: u.is_superuser)
def admin_pdf_report(request):
    from django.template.loader import get_template
    from xhtml2pdf import pisa
    from django.db.models import Sum
    from django.utils import timezone
    
    payments = Payment.objects.all().order_by('-transaction_date')
    total_sales = payments.filter(status='Completed').aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'payments': payments,
        'total_sales': total_sales,
        'total_payments': payments.count(),
        'date': timezone.now()
    }
    
    template_path = 'payments/pdf_report.html'
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="sales_report.pdf"'
    
    template = get_template(template_path)
    html = template.render(context)
    
    pisa_status = pisa.CreatePDF(html, dest=response)
    
    if pisa_status.err:
        return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response
