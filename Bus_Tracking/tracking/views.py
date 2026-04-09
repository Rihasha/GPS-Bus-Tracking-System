from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import User, Bus, Route, BusStop, Notification, Schedule, BusLocationHistory
from .forms import PassengerRegistrationForm, LoginForm
from .utils import DijkstraAlgorithm
from django.db.models import Avg, Count
import json
import math

def index(request):
    return render(request, 'tracking/index.html')

def register_view(request):
    if request.method == 'POST':
        form = PassengerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = PassengerRegistrationForm()
    return render(request, 'tracking/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user:
                login(request, user)
                return redirect('dashboard')
    else:
        form = LoginForm()
    return render(request, 'tracking/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('index')

@login_required
def dashboard(request):
    buses = Bus.objects.filter(status='active')
    routes = Route.objects.all()
    notifications = request.user.notifications.all().order_by('-created_at')[:5]
    return render(request, 'tracking/dashboard.html', {
        'buses': buses,
        'routes': routes,
        'notifications': notifications
    })

@login_required
def live_tracking(request):
    return render(request, 'tracking/live_tracking.html')

@login_required
def bus_api(request):
    buses = Bus.objects.filter(status='active').values(
        'id', 'bus_number', 'current_lat', 'current_lon', 'speed', 'status', 'current_route__name'
    )
    return JsonResponse(list(buses), safe=False)

@login_required
def get_stops_api(request):
    stops = BusStop.objects.all().values('id', 'name', 'latitude', 'longitude')
    return JsonResponse(list(stops), safe=False)

@login_required
def shortest_path_api(request):
    start_stop_id = request.GET.get('start')
    end_stop_id = request.GET.get('end')
    
    if not start_stop_id or not end_stop_id:
        return JsonResponse({'error': 'Missing start or end stop'}, status=400)
    
    stops = BusStop.objects.all()
    routes = Route.objects.all()
    dijkstra = DijkstraAlgorithm(stops, routes)
    
    path_ids, distance = dijkstra.get_shortest_path(int(start_stop_id), int(end_stop_id))
    
    if path_ids:
        path_stops = []
        for sid in path_ids:
            stop = BusStop.objects.get(id=sid)
            path_stops.append({
                'id': stop.id,
                'name': stop.name,
                'lat': float(stop.latitude),
                'lng': float(stop.longitude)
            })
        return JsonResponse({'path': path_stops, 'distance': distance})
    else:
        return JsonResponse({'error': 'No path found'}, status=404)

@login_required
def route_details(request, route_id):
    route = get_object_or_404(Route, id=route_id)
    stops = route.routestop_set.all().order_by('order')
    return render(request, 'tracking/route_details.html', {'route': route, 'stops': stops})

@login_required
def notifications_page(request):
    notifications = request.user.notifications.all().order_by('-created_at')
    return render(request, 'tracking/notifications.html', {'notifications': notifications})

@login_required
def historical_data_view(request):
    history = BusLocationHistory.objects.all().order_by('-timestamp')[:100]
    return render(request, 'tracking/historical_data.html', {'history': history})

@login_required
def export_history_csv(request):
    """Generates a CSV export of all location history"""
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="bus_history.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Bus Number', 'Latitude', 'Longitude', 'Timestamp'])
    
    history = BusLocationHistory.objects.all().order_by('-timestamp')
    for h in history:
        writer.writerow([h.bus.bus_number, h.latitude, h.longitude, h.timestamp])
        
    return response

@login_required
def analytics_dashboard(request):
    # Basic analysis: Average speed per bus
    avg_speeds = Bus.objects.all().values('bus_number').annotate(avg_speed=Avg('speed'))
    # Most active routes
    route_traffic = BusLocationHistory.objects.values('bus__current_route__name').annotate(pings=Count('id')).order_by('-pings')
    
    return render(request, 'tracking/analytics.html', {
        'avg_speeds': avg_speeds,
        'route_traffic': route_traffic
    })

@login_required
def bus_eta_api(request, bus_id, stop_id):
    bus = get_object_or_404(Bus, id=bus_id)
    stop = get_object_or_404(BusStop, id=stop_id)
    
    # Calculate distance
    lat1, lon1 = float(bus.current_lat), float(bus.current_lon)
    lat2, lon2 = float(stop.latitude), float(stop.longitude)
    
    R = 6371 # km
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) * math.sin(d_lat / 2) +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(d_lon / 2) * math.sin(d_lon / 2))
    c = 2 * math.asin(math.sqrt(a))
    distance = R * c
    
    # ETA = Distance / Speed (in km/h) -> convert to minutes
    if bus.speed > 0:
        eta_minutes = (distance / float(bus.speed)) * 60
    else:
        eta_minutes = float('inf')
        
    return JsonResponse({
        'bus_id': bus.id,
        'stop_id': stop.id,
        'distance_km': round(distance, 2),
        'eta_minutes': round(eta_minutes, 1) if eta_minutes != float('inf') else "N/A"
    })

@login_required
def update_bus_location_api(request):
    """API for external trackers to update bus coordinates via GET or POST"""
    bus_id = request.GET.get('id')
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')
    speed = request.GET.get('speed', 0)

    if not all([bus_id, lat, lon]):
        return JsonResponse({'error': 'Missing parameters'}, status=400)

    bus = get_object_or_404(Bus, id=bus_id)
    bus.current_lat = lat
    bus.current_lon = lon
    bus.speed = speed
    bus.save()

    # Log to history
    BusLocationHistory.objects.create(
        bus=bus,
        latitude=lat,
        longitude=lon
    )

    # GEOFENCING: Trigger notifications if bus is near any stop
    from .utils import check_geofencing
    check_geofencing(bus, lat, lon)

    return JsonResponse({'status': 'success', 'bus': bus.bus_number, 'pos': [lat, lon]})

@login_required
def algorithm_details_view(request):
    """View to display algorithm details to admin"""
    if request.user.role != 'admin':
        return redirect('dashboard')
    
    return render(request, 'tracking/algorithm_info.html')
