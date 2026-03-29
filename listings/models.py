from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify
import uuid

class Agent(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='agent_profile')
    name = models.CharField(max_length=200)
    photo = models.ImageField(upload_to='photos/%Y/%m/%d/')
    description = models.TextField(blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(max_length=100) # Changed to EmailField for validation
    specialization = models.CharField(max_length=100, blank=True)
    is_verified = models.BooleanField(default=False)
    clearance_level = models.IntegerField(default=1)
    total_sales_volume = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.name} (Lvl {self.clearance_level})"

class Amenity(models.Model):
    name = models.CharField(max_length=100)
    icon_svg = models.TextField(blank=True, help_text="Raw SVG code for the icon")

    class Meta:
        verbose_name_plural = "Amenities"

    def __str__(self):
        return self.name

class Listing(models.Model):
    ASSET_CLASSES = [
        ('Residential', 'Residential'),
        ('Commercial', 'Commercial'),
        ('Industrial', 'Industrial'),
        ('Reserve', 'Sovereign Reserve'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    realtor = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name='listings') # Changed DO_NOTHING to PROTECT
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    address = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    zipcode = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    price = models.BigIntegerField() # Large assets may exceed standard Integer limits
    currency = models.CharField(max_length=3, default='USD')
    bedrooms = models.IntegerField()
    bathrooms = models.DecimalField(max_digits=3, decimal_places=1)
    sqft = models.IntegerField()
    lot_size = models.DecimalField(max_digits=8, decimal_places=2) # Increased for large estates
    asset_class = models.CharField(max_length=20, choices=ASSET_CLASSES, default='Residential')
    photo_main = models.ImageField(upload_to='photos/%Y/%m/%d/')
    video_url = models.URLField(blank=True)
    virtual_tour_link = models.URLField(blank=True)
    is_published = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_off_market = models.BooleanField(default=False)
    amenities = models.ManyToManyField(Amenity, blank=True)
    list_date = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def inquiry_count(self):
        """Fixes the AttributeError in your export view"""
        return self.inquiries.count()

    def __str__(self):
        return f"{self.title} | {self.city}"

class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField(upload_to='photos/%Y/%m/%d/')
    caption = models.CharField(max_length=200, blank=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

class Inquiry(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='inquiries')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=200)
    email = models.EmailField(max_length=100)
    phone = models.CharField(max_length=100)
    message = models.TextField(blank=True)
    priority_score = models.IntegerField(default=0)
    is_processed = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Inquiries"

    @property
    def is_priority(self):
        return self.priority_score > 50

class AssetAudit(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='audits')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=50) # CREATE, UPDATE, DELETE
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

class MarketReport(models.Model):
    TRENDS = [('UP', 'Increasing'), ('DOWN', 'Decreasing'), ('STABLE', 'Stable')]
    city = models.CharField(max_length=100)
    avg_price_sqft = models.DecimalField(max_digits=10, decimal_places=2)
    market_trend = models.CharField(max_length=10, choices=TRENDS)
    last_updated = models.DateTimeField(auto_now=True)

class Portfolio(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portfolio')
    tracked_assets = models.ManyToManyField(Listing, blank=True, related_name='portfolios')
    alert_frequency = models.CharField(max_length=20, default='weekly')