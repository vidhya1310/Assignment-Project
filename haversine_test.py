from listings.utils import haversine

# Ahmedabad to Vadodara should be approximately 100 km.
distance = haversine(23.0225, 72.5714, 22.3072, 73.1812)
assert 95 <= distance <= 115, distance
assert haversine(23.0225, 72.5714, 23.0225, 72.5714) == 0
print(f"Haversine tests passed: Ahmedabad to Vadodara = {distance:.1f} km")
