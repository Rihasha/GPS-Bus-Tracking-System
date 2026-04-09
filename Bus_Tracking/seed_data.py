import os
import django
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bus_project.settings')
django.setup()

from tracking.models import User, BusStop, Route, RouteStop, Bus, Schedule, Notification

def seed():
    # 1. Create Stops
    stops_data = [
        {"name": "Central Station", "lat": 40.7128, "lon": -74.0060},
        {"name": "Main Street Square", "lat": 40.7200, "lon": -74.0080},
        {"name": "Shopping Center", "lat": 40.7300, "lon": -74.0100},
        {"name": "City Hospital", "lat": 40.7400, "lon": -74.0120},
        {"name": "West Side Park", "lat": 40.7500, "lon": -74.0150},
    ]
    
    stops = []
    for s_data in stops_data:
        stop, created = BusStop.objects.get_or_create(
            name=s_data["name"],
            defaults={"latitude": Decimal(str(s_data["lat"])), "longitude": Decimal(str(s_data["lon"]))}
        )
        stops.append(stop)
    print("Stops created.")

    # 2. Create Route
    route, created = Route.objects.get_or_create(
        name="Downtown Loop",
        defaults={"source": "Central Station", "destination": "West Side Park"}
    )
    
    for i, stop in enumerate(stops):
        RouteStop.objects.get_or_create(route=route, stop=stop, defaults={"order": i})
    print("Route created.")

    # 3. Create Bus
    bus, created = Bus.objects.get_or_create(
        bus_number="B101",
        defaults={
            "license_plate": "NYK-2025",
            "current_route": route,
            "current_lat": Decimal("40.7128"),
            "current_lon": Decimal("-74.0060"),
            "speed": Decimal("35.5"),
            "status": "active"
        }
    )
    print("Bus created.")

    # 4. Create Notification for admin
    admin_user = User.objects.filter(is_superuser=True).first()
    if admin_user:
        Notification.objects.create(
            user=admin_user,
            message="Bus B101 is now active on Downtown Loop."
        )
    print("Seed data complete.")

if __name__ == "__main__":
    seed()
