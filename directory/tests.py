from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Mall, Floor, Store, SavedStore


class MallStoreDirectoryTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.shopper = User.objects.create_user(
            username='shopper1', email='s1@example.com', password='Password123!'
        )
        self.other_shopper = User.objects.create_user(
            username='shopper2', email='s2@example.com', password='Password123!'
        )
        self.admin = User.objects.create_user(
            username='admin1', email='a1@example.com', password='Password123!', is_staff=True
        )
        self.admin.profile.role = 'admin'
        self.admin.profile.save()

        self.mall = Mall.objects.create(
            name='SM Seaside City Cebu',
            city='Cebu City',
            address='SRP, Cebu City',
            created_by=self.admin,
        )
        self.floor = Floor.objects.create(
            mall=self.mall,
            floor_number=0,
            name='Ground Floor',
            map_notes='Near Mountain Wing',
            created_by=self.admin,
        )
        self.store = Store.objects.create(
            mall=self.mall,
            floor=self.floor,
            name='National Book Store',
            category='services',
            unit_code='GF-104',
            landmark_directions='Beside Cube Wing Entrance',
            created_by=self.admin,
        )

    # 1. Login required across core feature endpoints
    def test_01_directory_and_saved_views_require_login(self):
        protected_urls = [
            reverse('directory:store_list'),
            reverse('directory:mall_list'),
            reverse('directory:store_detail', args=[self.store.pk]),
            reverse('directory:saved_list'),
            reverse('directory:store_create'),
        ]
        for url in protected_urls:
            resp = self.client.get(url)
            self.assertRedirects(resp, f"{reverse('accounts:login')}?next={url}")

    # 2. Valid input: Admin creates Mall, Floor, and Store
    def test_02_admin_valid_crud_mall_floor_store(self):
        self.client.login(username='admin1', password='Password123!')

        resp = self.client.post(reverse('directory:mall_create'), {
            'name': 'Ayala Center Cebu',
            'city': 'Cebu City',
            'address': 'Cebu Business Park',
            'opening_hours': '10:00 AM - 9:00 PM',
        }, follow=True)
        self.assertRedirects(resp, reverse('directory:mall_list'))
        ayala = Mall.objects.get(name='Ayala Center Cebu')
        self.assertEqual(ayala.created_by, self.admin)

        resp = self.client.post(reverse('directory:floor_create'), {
            'mall': ayala.pk,
            'floor_number': 1,
            'name': '2nd Floor',
            'map_notes': 'Terraces wing',
        }, follow=True)
        self.assertRedirects(resp, reverse('directory:mall_list'))
        ayala_f2 = Floor.objects.get(mall=ayala, floor_number=1)

        resp = self.client.post(reverse('directory:store_create'), {
            'floor': ayala_f2.pk,
            'name': 'Jollibee',
            'category': 'dining',
            'unit_code': '2f-201',
            'landmark_directions': 'Near The Terraces escalator',
            'operating_hours': '10:00 AM - 9:00 PM',
            'is_open': True,
        }, follow=True)
        self.assertRedirects(resp, reverse('directory:store_list'))
        jollibee = Store.objects.get(name='Jollibee')
        self.assertEqual(jollibee.unit_code, '2F-201')
        self.assertEqual(jollibee.mall, ayala)

        # Update Store
        upd_resp = self.client.post(reverse('directory:store_update', args=[jollibee.pk]), {
            'floor': ayala_f2.pk,
            'name': 'Jollibee Terraces',
            'category': 'dining',
            'unit_code': '2F-201',
            'landmark_directions': 'Across cinema lobby',
            'operating_hours': '9:00 AM - 10:00 PM',
            'is_open': True,
        }, follow=True)
        self.assertRedirects(upd_resp, reverse('directory:store_detail', args=[jollibee.pk]))
        jollibee.refresh_from_db()
        self.assertEqual(jollibee.name, 'Jollibee Terraces')

        # Delete Store via POST
        del_resp = self.client.post(reverse('directory:store_delete', args=[jollibee.pk]), follow=True)
        self.assertRedirects(del_resp, reverse('directory:store_list'))
        self.assertFalse(Store.objects.filter(pk=jollibee.pk).exists())

    # 3. Invalid input: Mall validation (duplicate name & short address)
    def test_03_mall_form_rejects_duplicate_and_blank_inputs(self):
        self.client.login(username='admin1', password='Password123!')

        resp = self.client.post(reverse('directory:mall_create'), {
            'name': 'sm seaside city cebu',  # case-insensitive duplicate
            'city': '   ',
            'address': 'Hi',
            'opening_hours': '',
        })
        self.assertEqual(resp.status_code, 200)
        errors = resp.context['form'].errors
        self.assertIn('name', errors)
        self.assertIn('city', errors)
        self.assertIn('address', errors)
        self.assertIn('opening_hours', errors)

    # 4. Invalid input: Floor validation (out-of-range & duplicate floor_number)
    def test_04_floor_form_rejects_out_of_range_and_duplicate_number(self):
        self.client.login(username='admin1', password='Password123!')

        out_of_range = self.client.post(reverse('directory:floor_create'), {
            'mall': self.mall.pk,
            'floor_number': 99,
            'name': 'Sky Deck',
            'map_notes': '',
        })
        self.assertEqual(out_of_range.status_code, 200)
        self.assertIn('floor_number', out_of_range.context['form'].errors)

        duplicate = self.client.post(reverse('directory:floor_create'), {
            'mall': self.mall.pk,
            'floor_number': 0,
            'name': 'Another Ground Floor',
            'map_notes': '',
        })
        self.assertEqual(duplicate.status_code, 200)
        self.assertIn('floor_number', duplicate.context['form'].errors)

    # 5. Invalid input: Store validation (duplicate unit, bad regex, short directions)
    def test_05_store_form_rejects_invalid_unit_code_and_short_directions(self):
        self.client.login(username='admin1', password='Password123!')

        bad_format = self.client.post(reverse('directory:store_create'), {
            'floor': self.floor.pk,
            'name': 'Test Cafe',
            'category': 'dining',
            'unit_code': 'GF 104!!!',
            'landmark_directions': 'Hi',
            'operating_hours': '10:00 AM - 9:00 PM',
            'is_open': True,
        })
        self.assertEqual(bad_format.status_code, 200)
        self.assertIn('unit_code', bad_format.context['form'].errors)
        self.assertIn('landmark_directions', bad_format.context['form'].errors)

        dup_unit = self.client.post(reverse('directory:store_create'), {
            'floor': self.floor.pk,
            'name': 'Duplicate Unit Shop',
            'category': 'dining',
            'unit_code': 'gf-104',
            'landmark_directions': 'Near Main Entrance',
            'operating_hours': '10:00 AM - 9:00 PM',
            'is_open': True,
        })
        self.assertEqual(dup_unit.status_code, 200)
        self.assertIn('unit_code', dup_unit.context['form'].errors)

    # 6. Role-based access: Shopper blocked from Admin CRUD routes (GET and POST)
    def test_06_shopper_blocked_from_admin_crud_endpoints(self):
        self.client.login(username='shopper1', password='Password123!')

        for url in [
            reverse('directory:mall_create'),
            reverse('directory:floor_create'),
            reverse('directory:store_create'),
            reverse('directory:store_update', args=[self.store.pk]),
        ]:
            resp = self.client.get(url, follow=True)
            self.assertRedirects(resp, reverse('dashboard:shopper_dashboard'))

        del_resp = self.client.post(reverse('directory:store_delete', args=[self.store.pk]), follow=True)
        self.assertRedirects(del_resp, reverse('dashboard:shopper_dashboard'))
        self.assertTrue(Store.objects.filter(pk=self.store.pk).exists())

    # 7. Delete actions reject GET requests (POST only)
    def test_07_delete_actions_reject_get_requests(self):
        self.client.login(username='admin1', password='Password123!')
        saved = SavedStore.objects.create(user=self.admin, store=self.store, note='Admin pin')

        for url in [
            reverse('directory:mall_delete', args=[self.mall.pk]),
            reverse('directory:floor_delete', args=[self.floor.pk]),
            reverse('directory:store_delete', args=[self.store.pk]),
            reverse('directory:saved_delete', args=[saved.pk]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 405)

    # 8. Invalid URLs, IDs, and query parameters handled cleanly without 500
    def test_08_invalid_ids_and_query_params_do_not_crash(self):
        self.client.login(username='shopper1', password='Password123!')

        self.assertEqual(self.client.get(reverse('directory:store_detail', args=[999999])).status_code, 404)
        self.assertEqual(self.client.get(reverse('directory:saved_update', args=[999999])).status_code, 404)

        # Non-numeric mall ID & invalid category should return 200 without crashing
        resp = self.client.get(reverse('directory:store_list'), {'mall': 'not-a-number', 'category': 'invalid-cat'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'National Book Store')

    # 9. Shopper search and filter
    def test_09_shopper_can_search_and_filter_directory(self):
        self.client.login(username='shopper1', password='Password123!')

        match = self.client.get(reverse('directory:store_list'), {'q': 'National', 'category': 'services'})
        self.assertEqual(match.status_code, 200)
        self.assertContains(match, 'National Book Store')

        no_match = self.client.get(reverse('directory:store_list'), {'q': 'NonExistentBrand'})
        self.assertEqual(no_match.status_code, 200)
        self.assertNotContains(no_match, 'National Book Store')

    # 10. Shopper SavedStore CRUD & duplicate prevention
    def test_10_shopper_saved_stores_crud_and_duplicate_prevention(self):
        self.client.login(username='shopper1', password='Password123!')

        create_resp = self.client.post(reverse('directory:saved_create', args=[self.store.pk]), {
            'note': 'Buy art supplies',
        }, follow=True)
        self.assertRedirects(create_resp, reverse('directory:store_detail', args=[self.store.pk]))
        saved = SavedStore.objects.get(user=self.shopper, store=self.store)
        self.assertEqual(saved.note, 'Buy art supplies')

        # Duplicate bookmark does not create a second row
        self.client.post(reverse('directory:saved_create', args=[self.store.pk]), {'note': 'Duplicate'})
        self.assertEqual(SavedStore.objects.filter(user=self.shopper, store=self.store).count(), 1)

        # Update note
        upd_resp = self.client.post(reverse('directory:saved_update', args=[saved.pk]), {
            'note': 'Pick up notebooks at 4 PM',
        }, follow=True)
        self.assertRedirects(upd_resp, reverse('directory:saved_list'))
        saved.refresh_from_db()
        self.assertEqual(saved.note, 'Pick up notebooks at 4 PM')

        # Delete own bookmark
        del_resp = self.client.post(reverse('directory:saved_delete', args=[saved.pk]), follow=True)
        self.assertRedirects(del_resp, reverse('directory:saved_list'))
        self.assertFalse(SavedStore.objects.filter(pk=saved.pk).exists())

    # 11. Blocked access to another user's SavedStore record
    def test_11_user_cannot_view_edit_or_delete_other_users_saved_store(self):
        saved = SavedStore.objects.create(user=self.shopper, store=self.store, note='Private note')

        self.client.login(username='shopper2', password='Password123!')
        self.assertEqual(self.client.get(reverse('directory:saved_update', args=[saved.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('directory:saved_update', args=[saved.pk]), {'note': 'Hacked'}).status_code, 404)
        self.assertEqual(self.client.post(reverse('directory:saved_delete', args=[saved.pk])).status_code, 404)

        other_list = self.client.get(reverse('directory:saved_list'))
        self.assertNotContains(other_list, 'Private note')
        saved.refresh_from_db()
        self.assertEqual(saved.note, 'Private note')

    # 12. Custom 404 page renders cleanly when DEBUG=False
    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver', '127.0.0.1', 'localhost'])
    def test_12_custom_404_template_used_when_debug_false(self):
        resp = self.client.get('/this-page-does-not-exist-at-all/')
        self.assertEqual(resp.status_code, 404)
        self.assertTemplateUsed(resp, '404.html')
        self.assertContains(resp, 'Page Not Found', status_code=404)
