from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, BusStop, Route, RouteStop, Bus, Schedule, Notification, BusLocationHistory

class RouteStopInline(admin.TabularInline):
    model = RouteStop
    extra = 1

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('role', 'phone_number')}),
    )

@admin.register(BusStop)
class BusStopAdmin(admin.ModelAdmin):
    list_display = ('name', 'latitude', 'longitude')

@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'source', 'destination')
    inlines = [RouteStopInline]

@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('bus_number', 'license_plate', 'status', 'current_route', 'last_updated')
    list_filter = ('status', 'current_route')

@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('bus', 'route', 'departure_time', 'arrival_time')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'is_read', 'created_at')

@admin.register(BusLocationHistory)
class BusLocationHistoryAdmin(admin.ModelAdmin):
    list_display = ('bus', 'latitude', 'longitude', 'timestamp')
    readonly_fields = ('timestamp',)
