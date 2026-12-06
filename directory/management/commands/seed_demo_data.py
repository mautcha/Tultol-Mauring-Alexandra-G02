import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from accounts.models import Profile
from directory.models import Mall, Floor, Store, SavedStore


class Command(BaseCommand):
    help = "Seed idempotent demo malls, floors, stores, and test accounts (admin & shopper)."

    def handle(self, *args, **options):
        admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
        admin_password = os.environ.get('ADMIN_PASSWORD', 'Admin12345')
        shopper_username = os.environ.get('DEMO_SHOPPER_USERNAME', 'shopper')
        shopper_password = os.environ.get('DEMO_SHOPPER_PASSWORD', 'Shopper12345')

        with transaction.atomic():
            admin_user, _ = User.objects.get_or_create(
                username=admin_username,
                defaults={
                    'email': 'admin@tultol.local',
                    'first_name': 'Mall',
                    'last_name': 'Admin',
                    'is_staff': True,
                },
            )
            admin_user.is_staff = True
            admin_user.set_password(admin_password)
            admin_user.save()
            admin_profile, _ = Profile.objects.get_or_create(user=admin_user)
            admin_profile.role = 'admin'
            admin_profile.save()

            shopper_user, _ = User.objects.get_or_create(
                username=shopper_username,
                defaults={
                    'email': 'shopper@tultol.local',
                    'first_name': 'Maria',
                    'last_name': 'Santos',
                },
            )
            shopper_user.set_password(shopper_password)
            shopper_user.save()
            shopper_profile, _ = Profile.objects.get_or_create(user=shopper_user)
            shopper_profile.role = 'shopper'
            shopper_profile.save()

            malls_data = [
                {
                    'name': 'SM Seaside City Cebu',
                    'city': 'Cebu City',
                    'address': 'South Road Properties (SRP), Cebu City',
                    'opening_hours': '10:00 AM - 9:00 PM',
                    'floors': [
                        (0, 'Lower Ground Floor', 'Mountain Wing, Seaview Wing, and Cube Wing entrances'),
                        (1, 'Upper Ground Floor', 'City Wing atrium and Skypark escalators'),
                        (2, 'Second Floor', 'Cyberzone, cinema lobby, and dining strip'),
                    ],
                    'stores': [
                        (0, 'National Book Store', 'services', 'LG-104', 'Near Mountain Wing main entrance, beside Watsons'),
                        (0, 'SM Supermarket', 'grocery', 'LG-101', 'North end of Seaview Wing, right past the luggage counter'),
                        (1, 'Uniqlo', 'fashion', 'UG-210', 'Facing the central City Wing atrium near the glass elevator'),
                        (2, 'Power Mac Center', 'electronics', '2F-305', 'Inside Cyberzone, across from the main escalator'),
                    ],
                },
                {
                    'name': 'Ayala Center Cebu',
                    'city': 'Cebu City',
                    'address': 'Cardinal Rosales Ave, Cebu Business Park, Cebu City',
                    'opening_hours': '10:00 AM - 9:00 PM',
                    'floors': [
                        (0, 'Level 1 - The Terraces', 'Outdoor garden dining and main activity center'),
                        (1, 'Level 2 - Expansion Wing', 'Apparel boutiques, cafes, and bank row'),
                    ],
                    'stores': [
                        (0, 'Bo\'s Coffee', 'dining', 'L1-118', 'Ground level of The Terraces facing the lagoon stage'),
                        (0, 'BPI Branch & ATM', 'amenities', 'L1-102', 'Beside the Bohol Avenue entrance corridor'),
                        (1, 'Fully Booked', 'services', 'L2-215', 'Expansion Wing near the skybridge walkway'),
                    ],
                },
                {
                    'name': 'SM City Cebu',
                    'city': 'Cebu City',
                    'address': 'Juan Luna Ave, Mabolo, Cebu City',
                    'opening_hours': '10:00 AM - 9:00 PM',
                    'floors': [
                        (0, 'Upper Ground Floor', 'Main Mall and Northwing connector'),
                    ],
                    'stores': [
                        (0, 'Jollibee', 'dining', 'UG-112', 'Right next to the Northwing main entrance doors'),
                    ],
                },
            ]

            created_stores = []
            for m in malls_data:
                mall, _ = Mall.objects.get_or_create(
                    name=m['name'],
                    defaults={
                        'city': m['city'],
                        'address': m['address'],
                        'opening_hours': m['opening_hours'],
                        'created_by': admin_user,
                    },
                )
                floor_map = {}
                for fnum, fname, fnotes in m['floors']:
                    floor, _ = Floor.objects.get_or_create(
                        mall=mall,
                        floor_number=fnum,
                        defaults={'name': fname, 'map_notes': fnotes, 'created_by': admin_user},
                    )
                    floor_map[fnum] = floor

                for fnum, sname, scat, sunit, sdir in m['stores']:
                    store, _ = Store.objects.get_or_create(
                        floor=floor_map[fnum],
                        unit_code=sunit,
                        defaults={
                            'mall': mall,
                            'name': sname,
                            'category': scat,
                            'landmark_directions': sdir,
                            'operating_hours': m['opening_hours'],
                            'is_open': True,
                            'created_by': admin_user,
                        },
                    )
                    created_stores.append(store)

            if len(created_stores) >= 2:
                SavedStore.objects.get_or_create(
                    user=shopper_user,
                    store=created_stores[0],
                    defaults={'note': 'Pick up school notebooks'},
                )
                SavedStore.objects.get_or_create(
                    user=shopper_user,
                    store=created_stores[4] if len(created_stores) > 4 else created_stores[1],
                    defaults={'note': 'Meet friends for coffee at 3 PM'},
                )

        self.stdout.write(self.style.SUCCESS(
            f"Demo data seeded: {Mall.objects.count()} malls, {Floor.objects.count()} floors, "
            f"{Store.objects.count()} stores, test accounts '{admin_username}' & '{shopper_username}'."
        ))
