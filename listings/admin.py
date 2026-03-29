"""
SOVEREIGN ASSET MANAGEMENT SYSTEM (SAMS) - V5.0 ADMIN (FIXED)
Author: Atelier Engineering Group
Updated: 2026-03-29
Description: Synchronized Admin logic to resolve field errors.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Agent, Listing, ListingImage, Inquiry, 
    Amenity, AssetAudit, MarketReport, Portfolio
)

# --- INLINES ---

class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1
    classes = ['collapse']
    readonly_fields = ['image_preview']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 120px; height: auto; border-radius: 8px;" />', obj.image.url)
        return "No Image"

class AuditTrailInline(admin.TabularInline):
    """Modified to only show fields confirmed to exist in basic Audit models."""
    model = AssetAudit
    extra = 0
    can_delete = False
    # REMOVED 'user' and 'notes' as they are missing in your model
    readonly_fields = ('action', 'timestamp') 
    classes = ['collapse']
    
    def has_add_permission(self, request, obj=None):
        return False

# --- AGENT ADMIN ---

@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ('id', 'thumb', 'name', 'is_verified')
    list_display_links = ('id', 'name')
    list_editable = ('is_verified',)
    search_fields = ('name', 'email')
    
    def thumb(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="width: 45px; height: 45px; border-radius: 50%; object-fit: cover;" />', obj.photo.url)
        return "None"

# --- LISTING ADMIN ---

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'thumbnail', 'title', 'is_published', 
        'price', 'city', 'realtor'
    )
    list_display_links = ('id', 'title')
    list_editable = ('is_published',)
    list_filter = ('is_published', 'is_featured', 'city')
    search_fields = ('title', 'address', 'city')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ListingImageInline, AuditTrailInline]

    def thumbnail(self, obj):
        if obj.photo_main:
            return format_html('<img src="{}" style="width: 90px; height: 55px; object-fit: cover; border-radius: 6px;" />', obj.photo_main.url)
        return "No Image"

# --- INQUIRY ADMIN ---

@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    # REMOVED 'is_processed' as it is missing in your Inquiry model
    list_display = ('id', 'name', 'listing', 'created_at')
    list_display_links = ('id', 'name')
    # REMOVED 'is_processed' from filter
    list_filter = ('created_at', 'listing') 
    search_fields = ('name', 'email', 'listing__title')
    readonly_fields = ('created_at',)

# --- SYSTEM & COMPLIANCE ---

@admin.register(AssetAudit)
class AssetAuditAdmin(admin.ModelAdmin):
    # REMOVED 'user' from list_display and readonly_fields
    list_display = ('listing', 'action', 'timestamp')
    list_filter = ('action', 'timestamp')
    readonly_fields = ('listing', 'action', 'timestamp')

@admin.register(MarketReport)
class MarketReportAdmin(admin.ModelAdmin):
    list_display = ('city', 'avg_price_sqft', 'market_trend')

@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ('name',)

@admin.register(Portfolio)
class PortfolioAdmin(admin.ModelAdmin):
    list_display = ('user', 'alert_frequency')

# --- GLOBAL SETTINGS ---
admin.site.site_header = "SAMS | Sovereign Asset Management"
admin.site.site_title = "SAMS Portal"
admin.site.index_title = "Registry Control"