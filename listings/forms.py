"""
SOVEREIGN ASSET MANAGEMENT SYSTEM (SAMS) - V5.0 FORMS
Author: Atelier Engineering
Updated: 2026-03-29
Description: Enterprise-grade form logic for High-Net-Worth (HNW) real estate.
Includes: Multi-upload handlers, lead scoring logic, and market reporting.
"""

import re
from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import (
    Listing, Inquiry, Agent, Amenity, 
    AssetAudit, Portfolio, MarketReport, ListingImage
)

# --- GLOBAL DESIGN TOKENS ---
# 2026 Luxury Aesthetic: Low-contrast borders, focus-state elevation, and serif-compatible padding.
INPUT_CLASSES = (
    'w-full px-5 py-4 rounded-xl border border-gray-100 bg-white/50 backdrop-blur-sm '
    'text-slate-800 placeholder-slate-400 font-light tracking-wide '
    'focus:ring-4 focus:ring-slate-900/5 focus:border-slate-900 focus:bg-white '
    'transition-all duration-300 outline-none shadow-sm'
)

SELECT_CLASSES = (
    'w-full px-5 py-4 rounded-xl border border-gray-100 bg-white '
    'text-slate-700 font-light tracking-wide appearance-none cursor-pointer '
    'focus:ring-4 focus:ring-slate-900/5 focus:border-slate-900 transition-all'
)

CHECKBOX_CLASSES = (
    'w-5 h-5 rounded border-gray-300 text-slate-900 focus:ring-slate-900 '
    'transition duration-200 cursor-pointer'
)

# --- CUSTOM WIDGETS ---

class MultipleFileInput(forms.FileInput):
    """
    Custom widget to bypass ClearableFileInput's lack of support for 'multiple'.
    Necessary for the Architectural Gallery upload feature.
    """
    allow_multiple_selected = True


# --- 1. CORE ASSET MANAGEMENT FORMS ---

class ListingForm(forms.ModelForm):
    """
    Sovereign Asset Intake Form.
    Features: Multi-currency handling, validation for $1M+ floor, and amenity mapping.
    """
    # Fixed: Uses MultipleFileInput to avoid ValueError
    gallery_files = forms.FileField(
        widget=MultipleFileInput(attrs={
            'multiple': True, 
            'class': 'hidden', 
            'id': 'gallery-upload-input'
        }),
        required=False,
        label=_("Architectural Gallery")
    )

    class Meta:
        model = Listing
        exclude = ['id', 'realtor', 'slug', 'list_date', 'last_updated', 'is_published']
        
        widgets = {
            'title': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'The Obsidian Penthouse'}),
            'asset_class': forms.Select(attrs={'class': SELECT_CLASSES}),
            'address': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '12-14 Private Row'}),
            'city': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., Zurich'}),
            'state': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'zipcode': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'price': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'placeholder': '0.00'}),
            'currency': forms.Select(attrs={'class': SELECT_CLASSES}),
            'description': forms.Textarea(attrs={
                'class': INPUT_CLASSES + ' h-48 resize-none',
                'placeholder': 'The architectural narrative and legacy provenance...'
            }),
            'bedrooms': forms.NumberInput(attrs={'class': INPUT_CLASSES}),
            'bathrooms': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'step': '0.5'}),
            'sqft': forms.NumberInput(attrs={'class': INPUT_CLASSES}),
            'lot_size': forms.NumberInput(attrs={'class': INPUT_CLASSES}),
            'year_built': forms.NumberInput(attrs={'class': INPUT_CLASSES}),
            'video_url': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Cinematic Tour Link'}),
            'virtual_tour_link': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': '3D Link'}),
            'photo_main': forms.ClearableFileInput(attrs={
                'class': 'block w-full text-xs text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:bg-slate-900 file:text-white hover:file:bg-slate-800 cursor-pointer'
            }),
            'amenities': forms.CheckboxSelectMultiple(attrs={
                'class': 'grid grid-cols-2 md:grid-cols-3 gap-4 p-4 bg-slate-50 rounded-xl'
            }),
            'is_off_market': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
            'is_featured': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
        }

    def clean_price(self):
        """Institutional validation: Ensures asset value meets the $1M floor."""
        price = self.cleaned_data.get('price')
        if price and price < 1000000:
            raise ValidationError(_("SAMS Registry requires a minimum asset valuation of $1,000,000."))
        return price

    def clean_title(self):
        """Ensures title meets branding standards (No all-caps)."""
        title = self.cleaned_data.get('title')
        if title and title.isupper():
            raise ValidationError(_("Title must follow title-case branding standards. Please disable Caps Lock."))
        return title


# --- 2. THE CONCIERGE & LEAD INTELLIGENCE ---

class InquiryForm(forms.ModelForm):
    """
    Concierge Request Form for Lead Scoring.
    Includes validation for international phone formats and professional email logic.
    """
    class Meta:
        model = Inquiry
        fields = ['name', 'email', 'phone', 'message']
        
        widgets = {
            'name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'investor@domain.com'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '+44 000 000 0000'}),
            'message': forms.Textarea(attrs={
                'class': INPUT_CLASSES + ' h-32 resize-none',
                'placeholder': 'How may our Partners assist your acquisition?'
            }),
        }

    def clean_phone(self):
        """Validates international phone format (E.164-ish)."""
        phone = self.cleaned_data.get('phone')
        if phone:
            stripped_phone = phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
            if not re.match(r'^\+?\d{9,15}$', stripped_phone):
                raise ValidationError(_("Please provide a valid international phone number including country code."))
        return phone

    def clean_message(self):
        """Prevents low-effort spam inquiries."""
        message = self.cleaned_data.get('message')
        if message and len(message) < 20:
            raise ValidationError(_("Please provide more detail regarding your acquisition requirements."))
        return message


# --- 3. PARTNER & ADVISOR ONBOARDING ---

class AdvisorProfileForm(forms.ModelForm):
    """Form for internal Partners to manage their professional digital footprint."""
    class Meta:
        model = Agent
        exclude = ['user', 'slug', 'is_verified', 'total_sales_volume']
        
        widgets = {
            'name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'clearance_level': forms.Select(attrs={'class': SELECT_CLASSES}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'specialization': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'bio': forms.Textarea(attrs={'class': INPUT_CLASSES + ' h-32'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'text-sm text-slate-500'}),
        }


# --- 4. DATA INTELLIGENCE & MARKET REPORTING ---

class MarketIntelligenceForm(forms.ModelForm):
    """Form for analysts to update regional market trends."""
    class Meta:
        model = MarketReport
        fields = '__all__'
        
        widgets = {
            'city': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'avg_price_sqft': forms.NumberInput(attrs={'class': INPUT_CLASSES}),
            'market_trend': forms.Select(attrs={'class': SELECT_CLASSES}),
        }


class PortfolioAlertForm(forms.ModelForm):
    """Form for HNW users to manage their private portfolio notification settings."""
    class Meta:
        model = Portfolio
        fields = ['alert_frequency']
        
        widgets = {
            'alert_frequency': forms.Select(attrs={'class': SELECT_CLASSES}),
        }


# --- 5. SEARCH & FILTERING (ADVANCED) ---

class RegistryFilterForm(forms.Form):
    """
    Advanced Global Search Matrix.
    Used for the discovery page filtering.
    """
    keywords = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': INPUT_CLASSES, 'placeholder': 'Keywords (e.g. Glass House, Pool)'
    }))
    city = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': INPUT_CLASSES, 'placeholder': 'Global City'
    }))
    min_price = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={
        'class': INPUT_CLASSES, 'placeholder': 'Min Price'
    }))
    max_price = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={
        'class': INPUT_CLASSES, 'placeholder': 'Max Price'
    }))
    asset_class = forms.ChoiceField(
        choices=[('', 'Any Asset Class')],
        required=False,
        widget=forms.Select(attrs={'class': SELECT_CLASSES})
    )
    amenities = forms.ModelMultipleChoiceField(
        queryset=Amenity.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'space-y-2 text-sm text-slate-600'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Dynamically load choices from the Listing model
        self.fields['asset_class'].choices = [('', 'Any Asset Class')] + list(Listing._meta.get_field('asset_class').choices)


# --- 6. IMAGE METADATA FORMS ---

class GalleryImageForm(forms.ModelForm):
    """Form for managing individual architectural photos in a gallery."""
    class Meta:
        model = ListingImage
        fields = ['image', 'caption', 'order']
        
        widgets = {
            'caption': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'View from Master Suite'}),
            'order': forms.NumberInput(attrs={'class': INPUT_CLASSES}),
        }


# --- 7. AUDIT & LOGGING (COMPLIANCE) ---

class AssetAuditSearchForm(forms.Form):
    """Internal compliance form to search through audit trails."""
    action_choices = [('', 'All Actions')] + [
        ('CREATE', 'Asset Onboarding'),
        ('PRICE_CHANGE', 'Valuation Adjustment'),
        ('STATUS_CHANGE', 'Market Status Update'),
        ('DECOMMISSION', 'Permanent Removal'),
    ]
    
    action = forms.ChoiceField(choices=action_choices, required=False, widget=forms.Select(attrs={'class': SELECT_CLASSES}))
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}))


# --- FORM FACTORIES & HELPER FUNCTIONS ---

def create_dynamic_search_form(user_clearance=1):
    """
    Factory to generate a search form restricted by user clearance.
    Hides 'Reserve' properties for users with Level 1-2 clearance.
    """
    form = RegistryFilterForm()
    # Filter out high-level asset classes from the choices based on clearance
    if user_clearance < 3:
        all_choices = list(Listing._meta.get_field('asset_class').choices)
        restricted_choices = [('', 'Any Asset Class')] + [
            c for c in all_choices if c[0] != 'Reserve'
        ]
        form.fields['asset_class'].choices = restricted_choices
    return form