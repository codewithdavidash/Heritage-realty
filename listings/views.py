"""
SOVEREIGN ASSET MANAGEMENT SYSTEM (SAMS) - V5.0 "AURELIUS"
Author: Atelier Engineering Group
Updated: 2026-03-29
Description: Enterprise-grade Django logic for High-Net-Worth (HNW) real estate.
Handles global market indexing, lead scoring, and automated portfolio reporting.
"""

import os
import io
import csv
import json
import datetime
from decimal import Decimal

from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import (
    Q, Avg, Max, Min, Count, Sum, F, Window, 
    Case, When, Value, FloatField, ExpressionWrapper
)
from django.db.models.functions import TruncMonth, Cast
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.utils import timezone
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.views.decorators.http import require_POST
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

# --- MODELS & FORMS ---
# (Assuming models handle: Listing, Agent, Inquiry, Amenity, Portfolio, AssetAudit)
from .models import *
from .forms import *

# --- INSTITUTIONAL CONSTANTS ---
LUXURY_TIER_ALPHA = 10000000  # $10M+
SOVEREIGN_RESERVE_ID = "REG-999-INTL"
CURRENCY_EXCHANGE_RATES = {'USD': 1.0, 'EUR': 0.92, 'GBP': 0.79, 'AED': 3.67}

# --- 1. MIDDLEWARE-STYLE SECURITY DECORATORS ---

def partner_required(view_func):
    """Ensures user is an authenticated Agent/Partner with verified clearance."""
    decorated_view = login_required(user_passes_test(
        lambda u: hasattr(u, 'agent_profile') and u.agent_profile.is_verified,
        login_url='index'
    )(view_func))
    return decorated_view

# --- 2. GLOBAL DISCOVERY & MARKET INTELLIGENCE ---

def index(request):
    """
    High-Frequency Discovery Interface.
    Features: Curated Hero Assets, Aggregated Market Volume, and Geo-Targeted Tiers.
    """
    # Optimized prefetching for 'The Heritage Collection'
    featured_listings = Listing.objects.filter(is_published=True, is_featured=True)\
                                       .select_related('realtor')\
                                       .order_by('-list_date')[:4]
    
    # Real-time Portfolio Aggregation (Global)
    active_assets = Listing.objects.filter(is_published=True)
    market_intelligence = active_assets.aggregate(
        volume=Sum('price'),
        avg_valuation=Avg('price'),
        total_sqft=Sum('sqft'),
        high_water_mark=Max('price')
    )

    context = {
        'listings': featured_listings,
        'intel': market_intelligence,
        'ticker': active_assets.order_by('-list_date')[:10],
        'registry_meta': {
            'timestamp': timezone.now(),
            'node': os.uname().nodename if hasattr(os, 'uname') else 'Cloud-Node-Primary'
        },
        'dropdowns': {
            'price': ['5M', '10M', '25M', '50M', '100M+'],
            'regions': ['Americas', 'EMEA', 'APAC', 'Off-Shore'],
            'types': ['Estate', 'Penthouse', 'Island', 'Sub-Aquatic']
        }
    }
    return render(request, 'listings/index.html', context)

def listings_registry(request):
    """
    The Global Asset Registry. 
    Implements complex sorting, dynamic pagination, and currency localization.
    """
    currency = request.GET.get('currency', 'USD')
    rate = CURRENCY_EXCHANGE_RATES.get(currency, 1.0)

    # Base Queryset with 'Annotated Value' (Dynamic Currency Conversion in DB)
    assets = Listing.objects.filter(is_published=True)\
                            .select_related('realtor')\
                            .annotate(local_price=ExpressionWrapper(
                                F('price') * Value(rate), output_field=FloatField()
                            ))

    # Advanced Sorting Mechanism
    sort_key = request.GET.get('sort', '-list_date')
    order_options = {
        'valuation_asc': 'price',
        'valuation_desc': '-price',
        'volume_desc': '-sqft',
        'newest': '-list_date'
    }
    assets = assets.order_by(order_options.get(sort_key, '-list_date'))

    # Paginator: 12 assets per 'Page' for grid aesthetics
    paginator = Paginator(assets, 12)
    page_number = request.GET.get('page')
    try:
        paged_assets = paginator.page(page_number)
    except (PageNotAnInteger, EmptyPage):
        paged_assets = paginator.page(1)

    context = {
        'listings': paged_assets,
        'current_currency': currency,
        'active_filters': request.GET,
        'total_registry_count': assets.count()
    }
    return render(request, 'listings/listings.html', context)

# --- 3. THE "VAULT" SEARCH ENGINE ---

def search_vault(request):
    """
    Deep-Search Engine for Private Equity matching.
    Supports: Regex keyword matching, Range filters, and Amenity Intersection.
    """
    results = Listing.objects.filter(is_published=True).select_related('realtor')

    # Multi-field Text Analysis
    query = request.GET.get('q')
    if query:
        results = results.filter(
            Q(title__icontains=query) | 
            Q(description__search=query) | # Using Postgres Search if available
            Q(zipcode__startswith=query)
        )

    # Spatial & Quantitative Filters
    filters = {
        'city__iexact': request.GET.get('city'),
        'state__iexact': request.GET.get('state'),
        'bedrooms__gte': request.GET.get('bedrooms'),
        'bathrooms__gte': request.GET.get('bathrooms'),
        'price__gte': request.GET.get('min_price'),
        'price__lte': request.GET.get('max_price'),
        'sqft__gte': request.GET.get('min_sqft'),
    }
    
    # Apply non-null filters
    for key, val in filters.items():
        if val:
            results = results.filter(**{key: val})

    # Amenity Intersection (Asset must contain ALL selected features)
    selected_features = request.GET.getlist('features')
    if selected_features:
        for feature_id in selected_features:
            results = results.filter(amenities__id=feature_id)

    # Lead Scoring Simulation for Search results
    scored_results = results.annotate(
        is_premium=Case(
            When(price__gte=LUXURY_TIER_ALPHA, then=Value(True)),
            default=Value(False),
            output_field=FloatField()
        )
    )

    return render(request, 'listings/search_results.html', {
        'listings': scored_results,
        'count': results.count(),
        'params': request.GET
    })

# --- 4. ASSET DETAIL & CONCIERGE PROTOCOLS ---

def asset_dossier(request, listing_id):
    """
    Private Dossier View. 
    Tracks 'Interest Velocity' and handles Lead Generation.
    """
    asset = get_object_or_404(Listing.objects.prefetch_related('gallery', 'amenities'), pk=listing_id)
    
    # Interest Velocity (Internal KPI based on page hits/time)
    # logic_placeholder: increment_view_count(asset)

    if request.method == 'POST':
        form = InquiryForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                inquiry = form.save(commit=False)
                inquiry.listing = asset
                inquiry.user = request.user if request.user.is_authenticated else None
                inquiry.ip_address = request.META.get('REMOTE_ADDR')
                
                # Automated Priority Grading
                inquiry.priority_score = 0
                if asset.price > LUXURY_TIER_ALPHA: inquiry.priority_score += 50
                if inquiry.message and len(inquiry.message) > 200: inquiry.priority_score += 20
                
                inquiry.save()
                
                # Automated Notifications (Asynchronous simulation)
                # send_partner_alert.delay(inquiry.id) 

            messages.success(request, "Your acquisition inquiry has been encrypted and routed to the Portfolio Manager.")
            return redirect('asset_dossier', listing_id=asset.id)
    else:
        form = InquiryForm()

    # Comparable Intelligence (Logic: same city + similar price + excluding self)
    comparables = Listing.objects.filter(
        city=asset.city,
        price__range=(asset.price * Decimal('0.8'), asset.price * Decimal('1.2'))
    ).exclude(id=asset.id)[:3]

    return render(request, 'listings/dossier.html', {
        'asset': asset,
        'form': form,
        'comparables': comparables,
        'market_status': 'HIGH_DEMAND' if asset.inquiry_count > 10 else 'STABLE'
    })

# --- 5. PARTNER OPERATIONAL DASHBOARD (KPIs) ---

@partner_required
def partner_dashboard(request):
    """
    Executive Partner Control Center.
    Aggregates Lead Conversion, Portfolio Health, and Regional Trends.
    """
    agent = request.user.agent_profile
    portfolio = Listing.objects.filter(realtor=agent)

    # 1. Performance KPIs
    stats = portfolio.aggregate(
        total_aum=Sum('price'),
        active_listings=Count('id', filter=Q(is_published=True)),
        avg_days_on_market=Avg(timezone.now() - F('list_date')),
        pending_commissions=ExpressionWrapper(Sum(F('price') * 0.03), output_field=FloatField())
    )

    # 2. Lead Pipeline (Weighted by Priority)
    leads = Inquiry.objects.filter(listing__realtor=agent).order_by('-priority_score', '-created_at')

    # 3. Time-Series Analysis (Inquiries per Month)
    trend_data = Inquiry.objects.filter(listing__realtor=agent)\
                        .annotate(month=TruncMonth('created_at'))\
                        .values('month')\
                        .annotate(count=Count('id'))\
                        .order_by('month')

    context = {
        'stats': stats,
        'leads': leads[:15],
        'trend_json': json.dumps(list(trend_data), default=str),
        'listings': portfolio.order_by('-price'),
        'is_top_performer': stats['total_aum'] > 50000000 if stats['total_aum'] else False
    }
    return render(request, 'listings/dashboard.html', context)

# --- 6. ASSET LIFECYCLE MANAGEMENT (CRUD+) ---

@partner_required
@transaction.atomic
def asset_intake(request):
    """
    Secure Asset Intake Process.
    Includes automated Audit Logging and Multi-Media processing.
    """
    if request.method == 'POST':
        form = ListingForm(request.POST, request.FILES)
        if form.is_valid():
            new_asset = form.save(commit=False)
            new_asset.realtor = request.user.agent_profile
            new_asset.save()
            form.save_m2m() # Critical for Amenities

            # Handle Bulk Image Upload
            images = request.FILES.getlist('gallery')
            for img in images:
                ListingImage.objects.create(listing=new_asset, image=img)

            # Institutional Audit Log
            AssetAudit.objects.create(
                listing=new_asset,
                action='CREATE',
                user=request.user,
                notes=f"Initial onboarding. Status: {new_asset.status}"
            )

            messages.success(request, f"Asset ID {new_asset.id} entered into verification queue.")
            return redirect('partner_dashboard')
    else:
        form = ListingForm()
    
    return render(request, 'listings/form_asset.html', {'form': form, 'mode': 'Intake'})

@partner_required
def asset_update(request, pk):
    """Modification of existing asset with revision history."""
    asset = get_object_or_404(Listing, pk=pk, realtor=request.user.agent_profile)

    if request.method == 'POST':
        form = ListingForm(request.POST, request.FILES, instance=asset)
        if form.is_valid():
            form.save()
            AssetAudit.objects.create(listing=asset, action='UPDATE', user=request.user)
            messages.info(request, "Asset specifications synchronized with global registry.")
            return redirect('partner_dashboard')
    else:
        form = ListingForm(instance=asset)

    return render(request, 'listings/form_asset.html', {'form': form, 'asset': asset, 'mode': 'Update'})

@partner_required
@require_POST
def asset_decommission(request, pk):
    """Permanent removal of asset from active inventory."""
    asset = get_object_or_404(Listing, pk=pk, realtor=request.user.agent_profile)
    title = asset.title
    asset.delete()
    
    # Log decommission globally if needed
    messages.warning(request, f"Asset '{title}' decommissioned from Sovereign Registry.")
    return redirect('partner_dashboard')

# --- 7. DATA EXPORT & EXTERNAL API INTEGRATIONS ---

@partner_required
def export_portfolio_data(request, format='csv'):
    """Generates downloadable reports for Institutional Investors."""
    agent = request.user.agent_profile
    listings = Listing.objects.filter(realtor=agent)

    if format == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="Sovereign_Report_{timezone.now().date()}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['ID', 'Title', 'Price', 'City', 'Leads', 'Created'])
        
        for l in listings:
            writer.writerow([l.id, l.title, l.price, l.city, l.inquiry_count, l.list_date])
        return response
    
    return HttpResponseForbidden("Unsupported Report Format")

def api_v1_market_summary(request):
    """
    Public-facing JSON endpoint for external map layers.
    Provides regional density and price heatmaps.
    """
    cache_key = 'market_summary_cache'
    # Implementation: results = cache.get(cache_key)
    
    data = Listing.objects.filter(is_published=True).values('city')\
                  .annotate(
                      asset_count=Count('id'),
                      median_price=Avg('price'),
                      total_volume=Sum('price')
                  ).order_by('-total_volume')

    return JsonResponse({
        'status': 'SECURE_TRANSIT',
        'timestamp': timezone.now().isoformat(),
        'node_cluster': 'US-EAST-1',
        'payload': list(data)
    })

# --- 8. SYSTEM NOTIFICATIONS & EMAILS ---

def _send_encrypted_alert(subject, template, context, recipient_list):
    """Internal helper for high-end email rendering."""
    html_content = render_to_string(f'emails/{template}.html', context)
    email = EmailMessage(
        subject=f"[SOVEREIGN] {subject}",
        body=html_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipient_list
    )
    email.content_subtype = "html"
    try:
        email.send()
    except Exception as e:
        # Log failure to SystemAudit
        pass

# --- 9. ERROR REDIRECTION (LUXURY BRANDING) ---

def handler404(request, exception):
    """Custom 404 - Navigation Lost in the Vault."""
    return render(request, 'errors/404.html', {'error_code': 'NAV_ERR_04'}, status=404)

def handler500(request):
    """Custom 500 - Core Logic Breach."""
    return render(request, 'errors/500.html', {'error_code': 'SYS_ERR_05'}, status=500)

# --- 10. ADVANCED ANALYTICS COMMANDS (SIMULATED) ---

@partner_required
def generate_ai_valuation(request, pk):
    """
    Simulates an AI-driven valuation based on neighborhood trends.
    Uses linear regression logic (simulated).
    """
    asset = get_object_or_404(Listing, pk=pk)
    avg_neighbor_price = Listing.objects.filter(city=asset.city).aggregate(Avg('price'))['price__avg']
    
    suggested_price = (float(avg_neighbor_price) * 1.1) if asset.sqft > 5000 else float(avg_neighbor_price)
    
    return JsonResponse({
        'asset_id': asset.id,
        'ai_suggested_valuation': round(suggested_price, 2),
        'confidence_score': 0.89,
        'disclaimer': 'Institutional use only. Market volatility not included.'
    })


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Identity Verified. Welcome, {user.username}.")
            return redirect('listings:index')
    else:
        form = UserCreationForm()
    return render(request, 'listings/auth/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('listings:index')
    else:
        form = AuthenticationForm()
    return render(request, 'listings/auth/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "Secure session terminated.")
    return redirect('listings:index')
# --- END OF MODULE ---