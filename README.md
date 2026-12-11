# StayFinder – PG & Hostel Finder

**Brand:** StayFinder – Your Perfect Stay, Your Happy Place!  
**Live URL:** `https://YOUR_USERNAME.pythonanywhere.com` *(replace with your actual PythonAnywhere URL after deployment; this project has not been deployed from this workspace).*  
**Local URL:** http://127.0.0.1:8000/

StayFinder is a Django application for finding PG accommodation, managing owner listings, and tracking tenant bookings.

## Features

- Home page, PG listing cards, PG detail pages and responsive custom CSS (no Bootstrap dependency).
- Search by PG name, locality or city; filter by resident type and maximum monthly rent.
- Locality and PG database models with Django ORM.
- Owner and Tenant registration, login/logout, email-or-username login and role-based permissions.
- Only Owner accounts receive PG create/edit/delete permissions; tenants and anonymous visitors cannot open `/pgs/add/`.
- PG add/edit/delete forms, image uploads, locality management and rent validation (₹1,500–₹40,000).
- Yearly rent calculator, bed availability updates through Fetch API and JSON.
- Visit request form with phone/date validation, text-file logging and email notification.
- Owner/Tenant dashboards, nearby PG search using the Haversine formula and statistics.
- Booking creation, optional Razorpay TEST checkout and a login-protected My bookings page.
- My bookings shows the logged-in user's newest bookings first with PG name, locality, token amount and status.
- Django Admin for Locality, PG and Booking, including booking status filters and related-field search.
- Profile photo upload, OTP password reset and idle-session logout.

## Technology

- Python 3.13 recommended
- Django 5.2 or 6.x
- SQLite by default; optional MySQL/MariaDB
- HTML, CSS, JavaScript
- Pillow for image uploads
- Optional Razorpay test checkout

## Environment variables

The project reads these environment variable names. Set values in your local `.env` file or in your hosting provider's environment configuration. Never commit `.env`.

`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `USE_SMTP`, `DEFAULT_FROM_EMAIL`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`.

## Run from a fresh clone (Windows CMD)

```bat
git clone YOUR_GITHUB_REPOSITORY_URL
cd stayfinder_project
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
python manage.py check
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and test `/pgs/`, `/search/`, `/stats/`, `/nearby/`, `/members/signup/`, `/members/bookings/` and `/admin/`.

> Initial migrations (`listings/migrations/0001_initial.py`, `members/migrations/0001_initial.py`) are included. Run `python manage.py makemigrations` only after you change a model, and commit the generated files.

## Run tests

```bat
python manage.py test
```

The suite covers signup/login (incl. `?next=`), booking and payment, owner permissions, OTP reset and visit requests.

## Testing payments locally

With `DEBUG=True` and **no** Razorpay keys, a booking page shows a *demo payment* button that confirms the booking and reduces available beds, so the whole flow works without Razorpay. It is disabled automatically when `DEBUG=False` or when keys are set.

## First-time data setup

1. Sign up through `/members/signup/` and choose **Owner** for a PG owner account.
2. Owner role permissions are assigned automatically during signup after migrations have been applied.
3. For five photo-based sample listings, run `python manage.py seed_demo`. The command creates or updates Dream PG, Happy Stay PG, Krishna PG, Rose PG and Royal Comfort PG, and attaches their included images from `media/pg_photos/`.
4. The included names, rents, descriptions, addresses and amenities are illustrative demo content only. Verify and replace them with actual property information before publishing. Add or edit localities and PG listings using the Owner account or Django Admin.
5. Add verified latitude and longitude to PG records to use Nearby Search.
6. Create tenant accounts using the **Tenant** role. Tenants can browse PGs and create bookings but cannot add PG listings.

## Test My bookings and Booking Admin

1. Create a tenant account named `tenant_test` from the signup page (choose Tenant).
2. Create at least one PG in Admin and sign in as `tenant_test`.
3. Open a PG detail page and reserve a bed twice to create two pending bookings. In Admin, edit one booking's status to `paid` and leave the other as `pending`.
4. Open `/members/bookings/`. The table should show both rows, newest first, including PG name, locality, amount and status.
5. In `/admin/`, open Bookings, filter Status to Paid, then search for `tenant_test`. The Booking admin search fields use `tenant__username` and `pg__name`.

## Optional MySQL configuration

Create an empty MySQL database and configure `DB_ENGINE=mysql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT` in `.env`. Then run:

```bat
python manage.py migrate
```

SQLite is the default for a fresh local setup, so MySQL is not required to start the project.

## Optional email and payment configuration

- Email uses Django's console backend by default; visit-request emails and password-reset OTPs are printed in the runserver console.
- To enable SMTP, set `USE_SMTP=1` and configure the `EMAIL_*` variables.
- Razorpay is optional. Add your Razorpay TEST Key ID and Key Secret to `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in `.env` to enable test checkout. Browsing and booking history work without Razorpay.

## PythonAnywhere deployment checklist

1. Push the completed source and generated migration files to your GitHub repository.
2. In PythonAnywhere Bash, clone the repository and create/activate a virtual environment.
3. Install dependencies with `pip install -r requirements.txt`.
4. Configure environment variables, including a strong `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, and your PythonAnywhere MySQL database values.
5. Configure the WSGI file to add the project directory to `sys.path` and set `DJANGO_SETTINGS_MODULE=stayfinder_project.settings`.
6. Run `python manage.py migrate` and `python manage.py collectstatic --noinput`.
7. Configure the `/static/` mapping to the `staticfiles` directory and `/media/` mapping to the `media` directory if user uploads are enabled on the selected hosting plan.
8. Reload the web app and test `/`, `/pgs/`, `/search/`, `/stats/`, `/nearby/`, `/members/bookings/`, `/pgs/add/` and `/admin/` as anonymous, `tenant_test` and `owner_test` users.
9. Confirm that only `owner_test` can access `/pgs/add/`. A tenant should be redirected to login if anonymous and receive HTTP 403 if authenticated without permission.
10. Replace the Live URL at the top of this README with the actual deployed URL and submit the GitHub repository link.

**Deployment status:** GitHub push and PythonAnywhere deployment require your own account credentials and have not been performed by this project generator.

## Security notes

- Never commit `.env`, passwords, private keys, API tokens or uploaded user media.
- Set `DEBUG=False` on the live server and use a strong environment-provided `SECRET_KEY`.
- Use only Razorpay Test Mode credentials while testing. Never expose the Key Secret in templates or JavaScript.
