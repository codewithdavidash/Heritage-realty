"""
SOVEREIGN ASSET MANAGEMENT SYSTEM (SAMS) - V5.0 "AURELIUS" ROUTING
Author: Atelier Engineering Group
Updated: 2026-03-29
Description: Synchronized routing for the Aurelius View Layer.
"""

from django.urls import path
from . import views

# --- NAMESPACE ---
# Essential for {% url 'listings:filename' %}
app_name = 'listings'

urlpatterns = [
    # --- 1. GLOBAL DISCOVERY & MARKET INTELLIGENCE ---
    # Primary Landing Experience
    path('', views.index, name='index'),
    
    # Global Asset Registry (The Collection)
    path('registry/', views.listings_registry, name='listings'), 
    
    # Deep-Search Engine (The Vault Filter)
    path('discovery/search/', views.search_vault, name='search'),

    # Private Dossier View (Asset Detail)
    # Note: Using <uuid:listing_id> to match your asset_dossier function signature
    path('asset/<uuid:listing_id>/', views.asset_dossier, name='asset_detail'),


    # --- 2. AUTHENTICATION PROTOCOLS (THE GATEWAY) ---
    # Secure Entry Point
    path('auth/portal/', views.login_view, name='login'),
    
    # Credentials Acquisition
    path('auth/register/', views.register_view, name='register'),
    
    # Session Termination (Secure Logout)
    path('auth/terminate/', views.logout_view, name='logout'),


    # --- 3. PARTNER OPERATIONAL DASHBOARD (THE VAULT) ---
    # Executive Overview (KPIs)
    path('vault/dashboard/', views.partner_dashboard, name='dashboard'),
    
    # Data Export for Institutional Investors (CSV/Report Generation)
    path('vault/intelligence/export/', views.export_portfolio_data, name='export_leads'),


    # --- 4. ASSET LIFECYCLE MANAGEMENT (CRUD+) ---
    # Secure Asset Intake
    path('vault/acquire/', views.asset_intake, name='create_asset'),
    
    # Record Modification (Asset Update)
    path('vault/update/<uuid:pk>/', views.asset_update, name='update_asset'),
    
    # Permanent Record Removal (Decommission)
    path('vault/decommission/<uuid:pk>/', views.asset_decommission, name='delete_asset'),


    # --- 5. COMMUNICATION & INTAKE PROTOCOLS ---
    # IMPORTANT: Your asset_dossier handles POST inquiries locally.
    # We point 'inquiry' to asset_dossier so {% url 'listings:inquiry' %} 
    # has a valid target if called, or you can rename the form action in the HTML.
    path('asset/<uuid:listing_id>/inquire/', views.asset_dossier, name='inquiry'),


    # --- 6. INSTITUTIONAL API & AI SERVICES ---
    # Public-facing JSON Market Summary
    path('api/v1/market-summary/', views.api_v1_market_summary, name='api_market_summary'),
    
    # AI-Driven Valuation Endpoint
    path('api/v1/ai-valuation/<uuid:pk>/', views.generate_ai_valuation, name='api_ai_valuation'),
]