from django.db import models
from django.contrib.auth.models import User

class Payment(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    litres = models.PositiveIntegerField()
    mpesa_receipt = models.CharField(max_length=50, blank=True, null=True)
    transaction_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    is_released = models.BooleanField(default=False)
    
    # Store the CheckoutRequestID to link callback to payment
    checkout_request_id = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.litres}L - {self.status}"

class Tank(models.Model):
    capacity = models.PositiveIntegerField(default=10000, help_text="Total capacity in Litres")
    current_level = models.PositiveIntegerField(default=10000, help_text="Current water level in Litres")
    last_filled = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Main Tank ({self.current_level}/{self.capacity} L)"

class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('Electricity', 'Electricity'),
        ('Maintenance', 'Maintenance'),
        ('Salary', 'Salary'),
        ('Restock', 'Water Restock'),
        ('Other', 'Other'),
    ]
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category} - {self.amount}"

class LoyaltyPoints(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    points = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} - {self.points} Pts"
