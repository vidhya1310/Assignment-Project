import re
from datetime import date
from django import forms
from .models import PG, Locality


class VisitRequestForm(forms.Form):
    visitor_name = forms.CharField(max_length=50, label="Your name")
    email = forms.EmailField(label="Email address")
    phone = forms.CharField(max_length=10, min_length=10, label="Mobile number")
    visit_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    people_count = forms.IntegerField(min_value=1, max_value=4, label="Number of visitors")

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not re.fullmatch(r"[6-9]\d{9}", phone):
            raise forms.ValidationError("Enter a valid 10-digit Indian mobile number.")
        return phone

    def clean_visit_date(self):
        visit_date = self.cleaned_data["visit_date"]
        if visit_date < date.today():
            raise forms.ValidationError("Visit date cannot be in the past.")
        return visit_date


class PGForm(forms.ModelForm):
    class Meta:
        model = PG
        fields = ["name", "locality", "monthly_rent", "gender_type", "available_beds", "photo", "description", "address", "amenities", "latitude", "longitude"]
        labels = {"monthly_rent": "Monthly rent (₹)", "available_beds": "Available beds", "gender_type": "Residents"}
        help_texts = {"monthly_rent": "Rent per bed in ₹ (₹1,500–₹40,000).", "available_beds": "Enter a value from 0 to 20."}
        widgets = {
            "monthly_rent": forms.NumberInput(attrs={"min": 1500, "max": 40000}),
            "available_beds": forms.NumberInput(attrs={"min": 0, "max": 20}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "latitude": forms.NumberInput(attrs={"step": "any", "placeholder": "e.g. 23.0225"}),
            "longitude": forms.NumberInput(attrs={"step": "any", "placeholder": "e.g. 72.5714"}),
        }

    def clean_monthly_rent(self):
        rent = self.cleaned_data["monthly_rent"]
        if not 1500 <= rent <= 40000:
            raise forms.ValidationError("Rent must be between ₹1,500 and ₹40,000.")
        return rent

    def clean_available_beds(self):
        beds = self.cleaned_data["available_beds"]
        if not 0 <= beds <= 20:
            raise forms.ValidationError("Available beds must be between 0 and 20.")
        return beds


class LocalityForm(forms.ModelForm):
    class Meta:
        model = Locality
        fields = ["name", "city"]
        labels = {"name": "Locality name", "city": "City"}
