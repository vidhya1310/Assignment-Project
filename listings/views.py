import json
import os
import random
from datetime import date
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.db import transaction
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import PG, Locality, Booking
from .forms import PGForm, LocalityForm, VisitRequestForm
from .utils import haversine


def _owns_or_staff(user, pg):
    """Owners may manage only their own PGs; superusers may manage any PG."""
    return user.is_superuser or pg.owner_id == user.id


def home(request):
    featured = PG.objects.select_related("locality").all()[:6]
    return render(request, "listings/home.html", {"featured": featured})


def pg_list(request):
    pgs = PG.objects.select_related("locality").all()
    query = request.GET.get("q", "").strip()
    gender = request.GET.get("gender", "")
    max_price = request.GET.get("max_price", "")
    if query:
        from django.db.models import Q
        pgs = pgs.filter(Q(name__icontains=query) | Q(locality__name__icontains=query) | Q(locality__city__icontains=query))
    if gender in ["Boys", "Girls", "Any"]:
        pgs = pgs.filter(gender_type=gender)
    if max_price:
        try:
            pgs = pgs.filter(monthly_rent__lte=int(max_price))
        except ValueError:
            messages.error(request, "Maximum rent must be a number.")
    return render(request, "listings/pg_list.html", {"pgs": pgs.distinct(), "query": query, "gender": gender, "max_price": max_price})


def pg_detail(request, pk):
    pg = get_object_or_404(PG, pk=pk)
    return render(request, "listings/pg_detail.html", {"pg": pg})


@login_required
@permission_required("listings.add_pg", raise_exception=True)
def add_pg(request):
    if request.method == "POST":
        form = PGForm(request.POST, request.FILES)
        if form.is_valid():
            pg = form.save(commit=False)
            pg.owner = request.user
            pg.save()
            messages.success(request, "PG added successfully.")
            return redirect("pg_list")
    else:
        form = PGForm()
    return render(request, "listings/pg_form.html", {"form": form, "title": "Add PG"})


@login_required
@permission_required("listings.change_pg", raise_exception=True)
def edit_pg(request, pk):
    pg = get_object_or_404(PG, pk=pk)
    if not _owns_or_staff(request.user, pg):
        return HttpResponseForbidden("You can edit only your own PG listings.")
    if request.method == "POST":
        form = PGForm(request.POST, request.FILES, instance=pg)
        if form.is_valid():
            form.save()
            messages.success(request, "PG updated successfully.")
            return redirect("pg_detail", pk=pg.pk)
    else:
        form = PGForm(instance=pg)
    return render(request, "listings/pg_form.html", {"form": form, "title": "Edit PG"})


@login_required
@permission_required("listings.delete_pg", raise_exception=True)
def delete_pg(request, pk):
    pg = get_object_or_404(PG, pk=pk)
    if not _owns_or_staff(request.user, pg):
        return HttpResponseForbidden("You can delete only your own PG listings.")
    if request.method == "POST":
        pg.delete()
        messages.success(request, "PG deleted.")
        return redirect("pg_list")
    return render(request, "listings/delete_pg_confirm.html", {"pg": pg})


@login_required
@permission_required("listings.add_pg", raise_exception=True)
def add_locality(request):
    if request.method == "POST":
        form = LocalityForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Locality added.")
            return redirect("add_pg")
    else:
        form = LocalityForm()
    return render(request, "listings/pg_form.html", {"form": form, "title": "Add Locality"})


def visit_request(request):
    if request.method == "POST":
        form = VisitRequestForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            line = f"{data['visitor_name']} | {data['email']} | {data['phone']} | {data['visit_date']} | {data['people_count']}\n"
            with open(settings.BASE_DIR / "visit_requests.txt", "a", encoding="utf-8") as file:
                file.write(line)
            context = {"visitor": data, "pgs": PG.objects.all()[:3]}
            html = render_to_string("listings/emails/visit_email.html", context)
            email = EmailMultiAlternatives(
                "Your visit request is received",
                f"Hello {data['visitor_name']}, your visit request is received for {data['visit_date']}.",
                settings.DEFAULT_FROM_EMAIL, [data["email"]]
            )
            email.attach_alternative(html, "text/html")
            email.send()
            messages.success(request, f"Thank you, {data['visitor_name']}! Your visit request is received.")
            return redirect("visit_request")
    else:
        form = VisitRequestForm()
    return render(request, "listings/visit_request.html", {"form": form})


@login_required
@permission_required("listings.change_pg", raise_exception=True)
@require_POST
def update_beds(request, pk):
    try:
        payload = json.loads(request.body)
        if not isinstance(payload, dict):
            return JsonResponse({"error": "JSON body must be an object."}, status=400)
        beds = payload.get("available_beds")
        if isinstance(beds, bool) or not isinstance(beds, int) or not 0 <= beds <= 20:
            return JsonResponse({"error": "Beds must be an integer between 0 and 20."}, status=400)
        pg = get_object_or_404(PG, pk=pk)
        if not _owns_or_staff(request.user, pg):
            return JsonResponse({"error": "You can update beds only for your own PG listings."}, status=403)
        pg.available_beds = beds
        pg.save(update_fields=["available_beds"])
        return JsonResponse({"pk": pg.pk, "name": pg.name, "available_beds": beds})
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"error": "Invalid JSON body."}, status=400)


@login_required
def dashboard(request):
    if request.user.groups.filter(name="Owner").exists():
        pgs = PG.objects.filter(owner=request.user)
        total_beds = sum(pg.available_beds for pg in pgs)
        return render(request, "listings/owner_dashboard.html", {"pgs": pgs, "total_beds": total_beds})
    pgs = PG.objects.filter(available_beds__gt=0).order_by("monthly_rent")[:5]
    return render(request, "listings/tenant_dashboard.html", {"pgs": pgs})


@login_required
def book_pg(request, pk):
    if request.method != "POST":
        return redirect("pg_detail", pk=pk)
    with transaction.atomic():
        pg = get_object_or_404(PG.objects.select_for_update(), pk=pk)
        if pg.available_beds < 1:
            messages.error(request, "Sorry, no beds are currently available.")
            return redirect("pg_detail", pk=pk)
        booking = Booking.objects.create(tenant=request.user, pg=pg, token_amount=1000)
    return redirect("booking_detail", booking_id=booking.pk)


@login_required
def booking_detail(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    razorpay_ready = bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)
    return render(request, "listings/booking_detail.html", {
        "booking": booking,
        "razorpay_ready": razorpay_ready,
        "demo_payment_ready": settings.DEBUG and not razorpay_ready,
    })


@login_required
def edit_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    if booking.status != "pending":
        messages.error(request, "Only pending bookings can be edited.")
        return redirect("my_bookings")

    available_pgs = PG.objects.filter(available_beds__gt=0).select_related("locality").order_by("name")
    if request.method == "POST":
        pg_id = request.POST.get("pg")
        selected_pg = get_object_or_404(PG, pk=pg_id)
        if selected_pg.available_beds < 1:
            messages.error(request, "This PG has no available beds. Please choose another PG.")
        else:
            booking.pg = selected_pg
            # A new Razorpay order is created at checkout for the updated booking.
            booking.razorpay_order_id = ""
            booking.save(update_fields=["pg", "razorpay_order_id"])
            messages.success(request, "Your booking has been updated.")
            return redirect("booking_detail", booking_id=booking.pk)
    return render(request, "listings/edit_booking.html", {
        "booking": booking,
        "available_pgs": available_pgs,
    })


@login_required
@require_POST
def remove_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    if booking.status == "paid":
        messages.error(request, "Paid bookings cannot be removed here. Please contact support for cancellation.")
        return redirect("my_bookings")
    booking.delete()
    messages.success(request, "Booking removed successfully.")
    return redirect("my_bookings")


@login_required
@require_POST
def create_checkout(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    if booking.status != "pending":
        messages.info(request, "This booking is no longer pending.")
        return redirect("booking_detail", booking_id=booking.pk)

    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        messages.error(request, "Razorpay keys are not configured. Add them to your .env file.")
        return redirect("booking_detail", booking_id=booking.pk)

    try:
        import razorpay
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        order = client.order.create(data={
            "amount": booking.token_amount * 100,
            "currency": "INR",
            "receipt": f"stayfinder_booking_{booking.pk}",
            "notes": {"booking_id": str(booking.pk), "pg_name": booking.pg.name},
        })
        booking.razorpay_order_id = order["id"]
        booking.save(update_fields=["razorpay_order_id"])
    except Exception:
        messages.error(request, "Unable to start Razorpay payment. Please check your API keys and try again.")
        return redirect("booking_detail", booking_id=booking.pk)

    return render(request, "listings/payment_checkout.html", {
        "booking": booking,
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "razorpay_order_id": order["id"],
        "amount_paise": booking.token_amount * 100,
        "customer_name": request.user.get_full_name() or request.user.get_username(),
        "customer_email": getattr(request.user, "email", ""),
    })


@login_required
@require_POST
def payment_success(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    payment_id = request.POST.get("razorpay_payment_id", "")
    order_id = request.POST.get("razorpay_order_id", "")
    signature = request.POST.get("razorpay_signature", "")

    if booking.status == "paid":
        return redirect("booking_detail", booking_id=booking.pk)
    if not all([payment_id, order_id, signature]) or order_id != booking.razorpay_order_id:
        messages.error(request, "Payment details could not be verified. Please contact support if money was deducted.")
        return redirect("booking_detail", booking_id=booking.pk)

    try:
        import razorpay
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        client.utility.verify_payment_signature({
            "razorpay_order_id": booking.razorpay_order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        })
        payment = client.payment.fetch(payment_id)
        if payment.get("order_id") != booking.razorpay_order_id:
            raise ValueError("Payment order does not match booking")
        if payment.get("amount") != booking.token_amount * 100:
            raise ValueError("Payment amount does not match booking")
        if payment.get("status") != "captured":
            messages.warning(request, "Payment is not captured yet. Please wait or contact support.")
            return redirect("booking_detail", booking_id=booking.pk)
    except Exception:
        messages.error(request, "Razorpay payment verification failed. If money was deducted, please contact support.")
        return redirect("booking_detail", booking_id=booking.pk)

    status = _mark_paid(booking, payment_id)
    if status == "paid":
        messages.success(request, "Payment successful! Your PG booking is confirmed.")
    else:
        messages.error(request, "Payment received, but no bed is available now. Please contact support for a refund.")
    return redirect("booking_detail", booking_id=booking.pk)


def _mark_paid(booking, payment_id):
    """Atomically confirm a booking and take one bed. Returns the final status."""
    with transaction.atomic():
        locked_booking = Booking.objects.select_for_update().get(pk=booking.pk)
        if locked_booking.status != "paid":
            pg = PG.objects.select_for_update().get(pk=locked_booking.pg_id)
            if pg.available_beds > 0:
                pg.available_beds -= 1
                pg.save(update_fields=["available_beds"])
                locked_booking.status = "paid"
                locked_booking.razorpay_payment_id = payment_id
            else:
                locked_booking.status = "failed"
            locked_booking.save(update_fields=["status", "razorpay_payment_id"])
        return locked_booking.status


@login_required
@require_POST
def demo_payment(request, booking_id):
    """Local-testing shortcut: confirm a booking without Razorpay.

    Only available when DEBUG is on and no Razorpay keys are configured.
    """
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    if not (settings.DEBUG and not (settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)):
        return HttpResponseForbidden("Demo payments are disabled.")
    if booking.status != "pending":
        messages.info(request, "This booking is no longer pending.")
    elif _mark_paid(booking, f"demo_{booking.pk}") == "paid":
        messages.success(request, "Demo payment recorded. Your booking is confirmed (no real money used).")
    else:
        messages.error(request, "No bed is available any more for this PG.")
    return redirect("booking_detail", booking_id=booking.pk)


@login_required
def payment_cancel(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, tenant=request.user)
    messages.warning(request, "Payment was cancelled. You can try again.")
    return redirect("booking_detail", booking_id=booking.pk)


@login_required
def my_bookings(request):
    bookings = (
        Booking.objects.filter(tenant=request.user)
        .select_related("pg__locality")
        .order_by("-created_at")
    )
    return render(request, "listings/my_bookings.html", {"bookings": bookings})


def nearby_pgs(request):
    try:
        lat = float(request.GET.get("lat", "23.0225"))
        lng = float(request.GET.get("lng", "72.5714"))
        radius = float(request.GET.get("radius_km", "5"))
        if radius < 0:
            raise ValueError
    except ValueError:
        messages.error(request, "Latitude, longitude and radius must be valid numbers; radius cannot be negative.")
        return render(request, "listings/nearby.html", {"pgs": [], "lat": "23.0225", "lng": "72.5714", "radius": "5"})
    results = []
    for pg in PG.objects.exclude(latitude__isnull=True).exclude(longitude__isnull=True).select_related("locality"):
        distance = haversine(lat, lng, pg.latitude, pg.longitude)
        if distance <= radius:
            results.append({"pg": pg, "distance": round(distance, 1)})
    results.sort(key=lambda item: item["distance"])
    return render(request, "listings/nearby.html", {"pgs": results, "lat": lat, "lng": lng, "radius": radius})


def stats(request):
    from django.db.models import Count, Avg
    data = {"total_pgs": PG.objects.count(), "localities": Locality.objects.count(),
            "average_rent": PG.objects.aggregate(avg=Avg("monthly_rent"))["avg"] or 0,
            "bookings": Booking.objects.count()}
    return render(request, "listings/stats.html", {"data": data})


def structure_check(request):
    return redirect("home")
