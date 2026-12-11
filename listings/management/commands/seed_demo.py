from django.core.management.base import BaseCommand
from listings.models import Locality, PG


class Command(BaseCommand):
    help = "Create five detailed sample Ahmedabad PG listings and attach their photos."

    def handle(self, *args, **options):
        # These are illustrative demo listings, not verified real properties.
        sample_data = [
            {
                "name": "Dream PG",
                "locality": "Maninagar",
                "rent": 7500,
                "gender": "Any",
                "beds": 4,
                "photo": "pg_photos/dream_pg.jpg",
                "address": "Maninagar, Ahmedabad, Gujarat (demo listing)",
                "description": (
                    "A bright and comfortable shared accommodation with a study desk, "
                    "storage space and a pleasant room layout. Suitable for students and "
                    "working professionals looking for a practical stay in Maninagar."
                ),
                "amenities": "Bed, Study desk, Wardrobe, Fan, Window, Shared common area",
            },
            {
                "name": "Happy Stay PG",
                "locality": "Navrangpura",
                "rent": 8500,
                "gender": "Any",
                "beds": 3,
                "photo": "pg_photos/happy_stay_pg.jpg",
                "address": "Navrangpura, Ahmedabad, Gujarat (demo listing)",
                "description": (
                    "A welcoming shared-living space with a common dining area and "
                    "comfortable seating. A convenient sample option for students and "
                    "professionals who prefer a friendly community environment."
                ),
                "amenities": "Dining area, Seating space, Bookshelf, Plants, Fan, Lighting",
            },
            {
                "name": "Krishna PG",
                "locality": "Satellite",
                "rent": 9000,
                "gender": "Boys",
                "beds": 5,
                "photo": "pg_photos/krishna_pg.jpg",
                "address": "Satellite, Ahmedabad, Gujarat (demo listing)",
                "description": (
                    "A shared-room accommodation with multiple beds, a study corner "
                    "and storage. This demo listing is intended for residents looking "
                    "for a simple and organised place to stay."
                ),
                "amenities": "Shared beds, Study desk, Wardrobe, Fan, Window, Storage",
            },
            {
                "name": "Rose PG",
                "locality": "Vastrapur",
                "rent": 9500,
                "gender": "Girls",
                "beds": 3,
                "photo": "pg_photos/rose_pg.jpg",
                "address": "Vastrapur, Ahmedabad, Gujarat (demo listing)",
                "description": (
                    "A neatly arranged shared room with a soft colour theme, individual "
                    "beds and wardrobe storage. A sample girls' PG listing for students "
                    "and working women."
                ),
                "amenities": "Beds, Wardrobe, Curtains, Fan, Window, Storage",
            },
            {
                "name": "Royal Comfort PG",
                "locality": "Bopal",
                "rent": 11000,
                "gender": "Any",
                "beds": 2,
                "photo": "pg_photos/royal_comfort_pg.jpg",
                "address": "Bopal, Ahmedabad, Gujarat (demo listing)",
                "description": (
                    "A sample PG property featuring a building entrance and a simple, "
                    "comfortable accommodation concept. Contact the owner after replacing "
                    "this demo record with verified property and facility information."
                ),
                "amenities": "Secure entrance, Shared accommodation, Common facilities",
            },
        ]

        for item in sample_data:
            locality, _ = Locality.objects.get_or_create(
                name=item["locality"], city="Ahmedabad"
            )
            pg, created = PG.objects.update_or_create(
                name=item["name"],
                locality=locality,
                defaults={
                    "monthly_rent": item["rent"],
                    "gender_type": item["gender"],
                    "available_beds": item["beds"],
                    "photo": item["photo"],
                    "description": item["description"],
                    "address": item["address"],
                    "amenities": item["amenities"],
                },
            )
            action = "Created" if created else "Updated"
            self.stdout.write(f"{action}: {pg.name}")

        self.stdout.write(self.style.SUCCESS(
            "Five photo-ready demo PG listings are ready. Replace demo details with verified information before publishing."
        ))
