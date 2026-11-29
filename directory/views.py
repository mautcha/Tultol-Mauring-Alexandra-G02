from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.views.decorators.http import require_POST
from dashboard.views import role_required
from .models import Mall, Floor, Store, SavedStore
from .forms import MallForm, FloorForm, StoreForm, SavedStoreForm


# --- Shopper & Admin Directory Browsing ---

@login_required
def store_list_view(request):
    """Search and filter stores across malls, floors, and categories."""
    query = request.GET.get('q', '').strip()
    mall_id = request.GET.get('mall', '').strip()
    category = request.GET.get('category', '').strip()

    stores = Store.objects.select_related('mall', 'floor').all()
    if query:
        stores = stores.filter(
            Q(name__icontains=query)
            | Q(unit_code__icontains=query)
            | Q(landmark_directions__icontains=query)
        )
    if mall_id.isdigit():
        stores = stores.filter(mall_id=int(mall_id))
    valid_categories = {key for key, _ in Store.CATEGORY_CHOICES}
    if category in valid_categories:
        stores = stores.filter(category=category)
    else:
        category = ''

    malls = Mall.objects.all()
    is_admin = getattr(getattr(request.user, 'profile', None), 'role', 'shopper') == 'admin' or request.user.is_superuser
    saved_store_ids = set(
        SavedStore.objects.filter(user=request.user).values_list('store_id', flat=True)
    )

    return render(request, 'directory/store_list.html', {
        'stores': stores,
        'malls': malls,
        'categories': Store.CATEGORY_CHOICES,
        'query': query,
        'selected_mall': mall_id,
        'selected_category': category,
        'is_admin': is_admin,
        'saved_store_ids': saved_store_ids,
    })


@login_required
def store_detail_view(request, pk):
    """Display full store location, floor info, and landmark directions."""
    store = get_object_or_404(Store.objects.select_related('mall', 'floor'), pk=pk)
    is_admin = getattr(getattr(request.user, 'profile', None), 'role', 'shopper') == 'admin' or request.user.is_superuser
    saved_entry = SavedStore.objects.filter(user=request.user, store=store).first()
    return render(request, 'directory/store_detail.html', {
        'store': store,
        'is_admin': is_admin,
        'saved_entry': saved_entry,
    })


@login_required
def mall_list_view(request):
    """Browse all malls and their floor maps/levels."""
    malls = Mall.objects.prefetch_related('floors').all()
    is_admin = getattr(getattr(request.user, 'profile', None), 'role', 'shopper') == 'admin' or request.user.is_superuser
    return render(request, 'directory/mall_list.html', {
        'malls': malls,
        'is_admin': is_admin,
    })


# --- Mall Admin CRUD: Malls ---

@login_required
@role_required('admin')
def mall_create_view(request):
    """Allow Mall Admins to add a new mall."""
    if request.method == 'POST':
        form = MallForm(request.POST)
        if form.is_valid():
            mall = form.save(commit=False)
            mall.created_by = request.user
            mall.save()
            messages.success(request, f"Mall '{mall.name}' added successfully.")
            return redirect('directory:mall_list')
        messages.error(request, "Please fix the errors below.")
    else:
        form = MallForm()
    return render(request, 'directory/form.html', {
        'form': form,
        'title': 'Add Mall',
        'subtitle': 'Register a mall in Tultol.',
        'back_url': 'directory:mall_list',
    })


@login_required
@role_required('admin')
def mall_update_view(request, pk):
    """Allow Mall Admins to update a mall."""
    mall = get_object_or_404(Mall, pk=pk)
    if request.method == 'POST':
        form = MallForm(request.POST, instance=mall)
        if form.is_valid():
            form.save()
            messages.success(request, f"Mall '{mall.name}' updated successfully.")
            return redirect('directory:mall_list')
        messages.error(request, "Please fix the errors below.")
    else:
        form = MallForm(instance=mall)
    return render(request, 'directory/form.html', {
        'form': form,
        'title': f'Edit Mall: {mall.name}',
        'subtitle': 'Update mall details and hours.',
        'back_url': 'directory:mall_list',
    })


@login_required
@role_required('admin')
@require_POST
def mall_delete_view(request, pk):
    """Allow Mall Admins to delete a mall."""
    mall = get_object_or_404(Mall, pk=pk)
    name = mall.name
    mall.delete()
    messages.success(request, f"Mall '{name}' deleted.")
    return redirect('directory:mall_list')


# --- Mall Admin CRUD: Floors ---

@login_required
@role_required('admin')
def floor_create_view(request):
    """Allow Mall Admins to add a floor to a mall."""
    if request.method == 'POST':
        form = FloorForm(request.POST)
        if form.is_valid():
            floor = form.save(commit=False)
            floor.created_by = request.user
            floor.save()
            messages.success(request, f"Floor '{floor.name}' added to {floor.mall.name}.")
            return redirect('directory:mall_list')
        messages.error(request, "Please fix the errors below.")
    else:
        form = FloorForm()
    return render(request, 'directory/form.html', {
        'form': form,
        'title': 'Add Floor Level',
        'subtitle': 'Add a navigable floor level to a mall.',
        'back_url': 'directory:mall_list',
    })


@login_required
@role_required('admin')
def floor_update_view(request, pk):
    """Allow Mall Admins to update a floor."""
    floor = get_object_or_404(Floor, pk=pk)
    if request.method == 'POST':
        form = FloorForm(request.POST, instance=floor)
        if form.is_valid():
            form.save()
            messages.success(request, f"Floor '{floor.name}' updated.")
            return redirect('directory:mall_list')
        messages.error(request, "Please fix the errors below.")
    else:
        form = FloorForm(instance=floor)
    return render(request, 'directory/form.html', {
        'form': form,
        'title': f'Edit Floor: {floor.name}',
        'subtitle': f'Update floor details for {floor.mall.name}.',
        'back_url': 'directory:mall_list',
    })


@login_required
@role_required('admin')
@require_POST
def floor_delete_view(request, pk):
    """Allow Mall Admins to delete a floor."""
    floor = get_object_or_404(Floor, pk=pk)
    name = str(floor)
    floor.delete()
    messages.success(request, f"Floor '{name}' deleted.")
    return redirect('directory:mall_list')


# --- Mall Admin CRUD: Stores ---

@login_required
@role_required('admin')
def store_create_view(request):
    """Allow Mall Admins to add a store to the directory."""
    if request.method == 'POST':
        form = StoreForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                store = form.save(commit=False)
                store.mall = store.floor.mall
                store.created_by = request.user
                store.save()
            messages.success(request, f"Store '{store.name}' added to {store.mall.name}.")
            return redirect('directory:store_list')
        messages.error(request, "Please fix the errors below.")
    else:
        form = StoreForm()
    return render(request, 'directory/form.html', {
        'form': form,
        'title': 'Add Store / Tenant',
        'subtitle': 'Add a store with unit code and indoor directions.',
        'back_url': 'directory:store_list',
    })


@login_required
@role_required('admin')
def store_update_view(request, pk):
    """Allow Mall Admins to update a store."""
    store = get_object_or_404(Store, pk=pk)
    if request.method == 'POST':
        form = StoreForm(request.POST, instance=store)
        if form.is_valid():
            form.save()
            messages.success(request, f"Store '{store.name}' updated.")
            return redirect('directory:store_detail', pk=store.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = StoreForm(instance=store)
    return render(request, 'directory/form.html', {
        'form': form,
        'title': f'Edit Store: {store.name}',
        'subtitle': 'Update unit location, directions, or status.',
        'back_url': 'directory:store_list',
    })


@login_required
@role_required('admin')
@require_POST
def store_delete_view(request, pk):
    """Allow Mall Admins to remove a store."""
    store = get_object_or_404(Store, pk=pk)
    name = store.name
    store.delete()
    messages.success(request, f"Store '{name}' deleted.")
    return redirect('directory:store_list')


# --- Shopper Bookmarks: Saved Stores (user-owned CRUD) ---

@login_required
def saved_store_list_view(request):
    """List only the logged-in user's own saved stores."""
    saved_stores = SavedStore.objects.filter(user=request.user).select_related(
        'store', 'store__mall', 'store__floor'
    )
    return render(request, 'directory/saved_list.html', {
        'saved_stores': saved_stores,
    })


@login_required
@require_POST
def saved_store_create_view(request, store_pk):
    """Bookmark a store for the logged-in user using server-side form validation."""
    store = get_object_or_404(Store, pk=store_pk)
    form = SavedStoreForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Could not save store: note must be 200 characters or fewer.")
        return redirect('directory:store_detail', pk=store.pk)

    with transaction.atomic():
        saved, created = SavedStore.objects.get_or_create(
            user=request.user,
            store=store,
            defaults={'note': form.cleaned_data['note']},
        )
    if created:
        messages.success(request, f"Saved '{store.name}' to your bookmarks.")
    else:
        messages.info(request, f"'{store.name}' is already in your saved stores.")
    return redirect('directory:store_detail', pk=store.pk)


@login_required
def saved_store_update_view(request, pk):
    """Update the personal note on the user's own saved store."""
    saved = get_object_or_404(SavedStore, pk=pk, user=request.user)
    if request.method == 'POST':
        form = SavedStoreForm(request.POST, instance=saved)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated note for '{saved.store.name}'.")
            return redirect('directory:saved_list')
        messages.error(request, "Please fix the errors below.")
    else:
        form = SavedStoreForm(instance=saved)
    return render(request, 'directory/form.html', {
        'form': form,
        'title': f'Edit Note: {saved.store.name}',
        'subtitle': f'{saved.store.mall.name} — {saved.store.floor.name} ({saved.store.unit_code})',
        'back_url': 'directory:saved_list',
    })


@login_required
@require_POST
def saved_store_delete_view(request, pk):
    """Remove a store from the logged-in user's own saved list."""
    saved = get_object_or_404(SavedStore, pk=pk, user=request.user)
    name = saved.store.name
    saved.delete()
    messages.success(request, f"Removed '{name}' from your saved stores.")
    return redirect('directory:saved_list')
