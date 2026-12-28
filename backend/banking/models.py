import uuid
from datetime import timedelta

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("An email address is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        return self.create_user(email, password, **{**extra, "is_staff": True, "is_superuser": True})

    def get_by_natural_key(self, email):
        return self.get(email=email.lower())


class User(AbstractUser):
    """Signs in with an email address. Passwords are stored hashed."""
    username = None
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    privacy_version = models.CharField(max_length=20, blank=True, help_text="The privacy notice shown at sign-up.")
    privacy_seen_at = models.DateTimeField(null=True, blank=True)
    objects = UserManager()

    @property
    def subscription(self):
        """The subscription that gives access now, or the newest one."""
        rows = list(self.subscriptions.exclude(status=Subscription.Status.PENDING))
        return next((s for s in rows if s.gives_access), rows[0] if rows else None)

    @property
    def has_plus(self):
        s = self.subscription
        return bool(s and s.gives_access)


class AccountOption(models.Model):
    """One bank account a person can choose. Loaded from data/catalogue.json."""
    slug = models.SlugField(primary_key=True)
    bank = models.CharField(max_length=40, db_index=True)
    name = models.CharField(max_length=80)
    min_annual_income = models.PositiveIntegerField(default=0)
    max_annual_income = models.PositiveIntegerField(null=True, blank=True)
    monthly_fee = models.DecimalField(max_digits=8, decimal_places=2)
    overdraft_fee = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="Empty means no overdraft is offered.")
    needs_credit_card = models.BooleanField(default=False)
    includes_lounge = models.BooleanField(default=False)
    criteria = models.JSONField(help_text="The 16 comparison criteria as [label, value] pairs.")
    rules = models.JSONField(help_text="Fee and reward rules read by engine.py.")
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["bank", "min_annual_income", "monthly_fee"]

    def __str__(self):
        return f"{self.bank} {self.name}"


def amount(limit, default=0):
    return models.DecimalField(max_digits=11, decimal_places=2, default=default, validators=[MinValueValidator(0), MaxValueValidator(limit)])


def count(limit, default=0):
    return models.PositiveSmallIntegerField(default=default, validators=[MaxValueValidator(limit)])


class FinancialProfile(models.Model):
    """A user's income and spending. Amounts are rand a month unless the name says otherwise."""
    class Grocer(models.TextChoices):
        CHECKERS = "checkers", "Checkers"
        PICKNPAY = "picknpay", "Pick n Pay"
        WOOLWORTHS = "woolworths", "Woolworths"
        SPAR = "spar", "SPAR"
        FOODLOVERS = "foodlovers", "Food Lover's Market"
        OTHER = "other", "Other"

    class Pharmacy(models.TextChoices):
        CLICKS = "clicks", "Clicks"
        DISCHEM = "dischem", "Dis-Chem"
        OTHER = "other", "Other"

    class Fuel(models.TextChoices):
        ENGEN = "engen", "Engen"
        BP = "bp", "bp"
        SHELL = "shell", "Shell"
        SASOL = "sasol", "Sasol"
        CALTEX = "caltex", "Caltex"
        OTHER = "other", "Other"

    class CashPoint(models.TextChoices):
        OWN = "own", "Own bank ATM"
        OTHER = "other", "Another bank's ATM"
        TILL = "till", "Shop till"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    income = models.DecimalField("gross monthly income", max_digits=11, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1_000_000)])
    current_account = models.ForeignKey(AccountOption, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    credit_card = models.BooleanField(default=False)
    overdraft = models.BooleanField(default=False)
    lounge = models.BooleanField(default=False)
    switch_shops = models.BooleanField(default=False)
    level = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(5)])
    balance = amount(100_000_000)

    groceries = amount(200_000)
    grocer = models.CharField(max_length=12, choices=Grocer, default=Grocer.OTHER)
    healthy_share = count(100, 30)
    pharmacy = amount(100_000)
    pharmacy_store = models.CharField(max_length=12, choices=Pharmacy, default=Pharmacy.OTHER)
    baby = amount(100_000)
    fuel = amount(100_000)
    fuel_brand = models.CharField(max_length=12, choices=Fuel, default=Fuel.OTHER)
    rides = amount(100_000)
    other_card = amount(1_000_000)

    local_flights = count(200)  # a year
    local_fare = amount(100_000, 1500)  # each
    intl_trips = count(50)  # a year
    intl_fare = amount(500_000, 15000)  # each
    hotels = amount(2_000_000)  # a year
    car_hire = amount(1_000_000)  # a year

    cash_draws = count(60, 2)
    cash_amount = amount(10_000, 500)
    cash_at = models.CharField(max_length=8, choices=CashPoint, default=CashPoint.OWN)
    debits = count(100, 4)
    efts = count(200, 4)
    instants = count(200)
    instant_amount = amount(500_000, 500)
    deposit = amount(1_000_000)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user}"

    def as_engine_input(self):
        skip = {"id", "user", "current_account", "updated_at"}
        values = {f.name: getattr(self, f.name) for f in self._meta.concrete_fields if f.name not in skip}
        return {k: float(v) if isinstance(self._meta.get_field(k), models.DecimalField) else v for k, v in values.items()}


class QualifyingOption(models.Model):
    """An account the user qualifies for, with its monthly result. Rebuilt whenever the profile is saved."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="qualifying_options")
    account = models.ForeignKey(AccountOption, on_delete=models.CASCADE, related_name="+")
    rank = models.PositiveSmallIntegerField()
    net = models.DecimalField("net result a month", max_digits=12, decimal_places=2)
    monthly_fee = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_charges = models.DecimalField(max_digits=12, decimal_places=2)
    rewards = models.DecimalField(max_digits=12, decimal_places=2)
    interest = models.DecimalField(max_digits=12, decimal_places=2)
    reward_items = models.JSONField(default=dict)
    rewards_left_out = models.BooleanField(default=False)
    calculated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["rank"]
        constraints = [models.UniqueConstraint(fields=["user", "account"], name="one_result_per_user_and_account")]

    def __str__(self):
        return f"{self.user}: {self.rank}. {self.account}"


class SavedOption(models.Model):
    """An account the user put in their library. Kept when results are rebuilt."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_options")
    account = models.ForeignKey(AccountOption, on_delete=models.CASCADE, related_name="+")
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at"]
        constraints = [models.UniqueConstraint(fields=["user", "account"], name="saved_once")]

    def __str__(self):
        return f"{self.user}: {self.account}"


class Subscription(models.Model):
    """A Plus subscription at PayFast. Kept without the user's details if they delete their account."""
    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for payment"
        ACTIVE = "active", "Active"
        CANCELLED = "cancelled", "Cancelled"

    GRACE = timedelta(days=3)  # a renewal notice can arrive late

    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="subscriptions")
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    token = models.CharField(max_length=64, blank=True, help_text="PayFast's id for the subscription.")
    paid_until = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user or 'Deleted user'}: {self.get_status_display()}"

    @property
    def gives_access(self):
        if not self.paid_until:
            return False
        grace = self.GRACE if self.status == self.Status.ACTIVE else timedelta()
        return timezone.localdate() <= self.paid_until + grace


class Payment(models.Model):
    """One payment PayFast confirmed. Card details never reach this app."""
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name="payments")
    payfast_id = models.CharField(max_length=40, unique=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"R{self.amount} ({self.payfast_id})"


class Conversation(models.Model):
    """A saved chat with one of the agents. Deleted with the user's account."""
    class Kind(models.TextChoices):
        ACCOUNTS = "accounts", "Finding an account"
        INSIGHTS = "insights", "Staff insights"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="conversations")
    kind = models.CharField(max_length=10, choices=Kind, default=Kind.ACCOUNTS)
    title = models.CharField(max_length=60)
    facts = models.JSONField(default=dict, help_text="Income and spending given in this chat. The user's profile changes only when they choose to save them.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["user", "kind", "-updated_at"])]

    def __str__(self):
        return f"Chat {self.pk}"


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=Role)
    content = models.TextField()
    topic = models.CharField(max_length=40, blank=True)
    blocked = models.CharField(max_length=30, blank=True, help_text="Why the safeguards stopped it. Empty if they didn't.")
    results = models.JSONField(null=True, blank=True, help_text="The accounts shown under an answer.")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"Message {self.pk}"
