from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Payment

class PaymentModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password123')
        
    def test_payment_creation(self):
        payment = Payment.objects.create(
            user=self.user,
            phone_number='0712345678',
            amount=20,
            litres=10
        )
        self.assertEqual(payment.status, 'Pending')
        self.assertEqual(payment.litres, 10)
        self.assertFalse(payment.is_released)

class ViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='password123')

    def test_login_required_dashboard(self):
        response = self.client.get('/')
        # Should redirect to login
        self.assertEqual(response.status_code, 302) 
        self.assertIn('/login/', response.url)

    def test_register_page(self):
        response = self.client.get('/register/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/register.html')

    def test_authenticated_dashboard(self):
        self.client.login(username='testuser', password='password123')
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'payments/dashboard.html')
