from django.shortcuts import render, redirect
import requests
import time
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
import csv
import os
from django.conf import settings
import json
from collections import Counter, defaultdict
import random
from datetime import datetime
from .models import UsersData, Watchlist

TMDB_API_KEY = getattr(settings, 'TMDB_API_KEY', '')

# Helper for OTP tries
OTP_TEST_VALUE = '1234'
OTP_MAX_TRIES = 3

# Custom authentication decorator for session-based auth
def custom_login_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_email'):
            return JsonResponse({'error': 'Authentication required'}, status=401)
        return view_func(request, *args, **kwargs)
    return wrapper

def get_current_user(request):
    """Helper function to get current user from session"""
    user_email = request.session.get('user_email')
    if not user_email:
        return None
    return UsersData.objects.filter(email=user_email).first()

# Helper to fetch movie details from TMDb
import requests
def fetch_tmdb_movie(tmdb_id):
    url = f'https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={TMDB_API_KEY}&language=en-US'
    r = requests.get(url)
    if r.status_code == 200:
        data = r.json()
        return {
            'tmdb_id': data['id'],
            'title': data['title'],
            'poster_path': data['poster_path'],
            'release_date': data.get('release_date'),
        }
    return None

# Remove read_users_csv and write_user_csv


# Registration view using UsersData
@csrf_exempt
def register_view(request):
    errors = {}
    form = {'email': '', 'username': ''}
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        form = {'email': email, 'username': username}
        if not email or not username or not password:
            errors['general'] = 'All fields are required.'
        elif not ("@" in email and "." in email):
            errors['email'] = 'Please enter a valid email address.'
        elif UsersData.objects.filter(username=username).exists():
            errors['username'] = 'Username already exists.'
        elif UsersData.objects.filter(email=email).exists():
            errors['email'] = 'Email already registered.'
        elif len(password) < 6:
            errors['password'] = 'Password must be at least 6 characters.'
        if not errors:
            user = UsersData(
                username=username,
                email=email,
                pfp='assets/pfp/default.jpeg'
            )
            user.set_password(password)
            user.save()
            request.session['user_id'] = user.id
            request.session['user_username'] = user.username
            request.session['user_email'] = user.email
            request.session['user_pfp'] = user.pfp
            return redirect('homepage')
    return render(request, 'movies/signup.html', {'errors': errors, 'form': form})

# Login view using UsersData
@csrf_exempt
def login_view(request):
    errors = {}
    form = {'email': ''}
    signup_success = request.session.pop('signup_success', False)
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        keep_signed_in = request.POST.get('keepSignedIn') == 'on'
        form = {'email': email, 'keepSignedIn': keep_signed_in}
        
        # Debug logging
        print(f"Login attempt - Email: {email}, Password length: {len(password)}")
        
        user = UsersData.objects.filter(email=email).first()
        if not email:
            errors['email'] = 'Email is required.'
        elif not ("@" in email and "." in email):
            errors['email'] = 'Email is invalid.'
        if not password:
            errors['password'] = 'Password is required.'
        if not errors:
            if user:
                print(f"User found: {user.email}, checking password...")
                if user.check_password(password):
                    print(f"Password check successful for {user.email}")
                    request.session['user_id'] = user.id
                    request.session['user_username'] = user.username
                    request.session['user_email'] = user.email
                    request.session['user_pfp'] = user.pfp
                    if keep_signed_in:
                        request.session.set_expiry(1209600)
                    else:
                        request.session.set_expiry(0)
                    return redirect('homepage')
                else:
                    print(f"Password check failed for {user.email}")
                    errors['general'] = 'Incorrect email or password.'
            else:
                print(f"No user found with email: {email}")
                errors['general'] = 'Incorrect email or password.'
    return render(request, 'movies/login.html', {'form': form, 'errors': errors, 'signup_success': signup_success})


def logout_view(request):
    logout(request)
    return redirect('login')


def homepage(request):
    if not request.session.get('user_email'):
        return redirect('login')
    return render(request, 'movies/homepage.html')

# Forgot password with local OTP and 3 tries
@csrf_exempt
def forgot_password_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        otp = request.POST.get('otp')
        step = request.POST.get('step')  # 'email' or 'otp'
        tries = request.session.get('otp_tries', 0)
        user = UsersData.objects.filter(email=email).first()
        if step == 'email':
            if not user:
                return JsonResponse({'success': False, 'error': 'Email not found.'})
            request.session['otp_tries'] = 0
            return JsonResponse({'success': True, 'message': 'OTP sent (testing: 1234)'})
        elif step == 'otp':
            if tries >= OTP_MAX_TRIES:
                return JsonResponse({'success': False, 'error': 'Maximum OTP attempts exceeded.'})
            if otp == OTP_TEST_VALUE:
                request.session['otp_tries'] = 0
                request.session['reset_email'] = email
                return JsonResponse({'success': True, 'message': 'OTP verified.'})
            else:
                request.session['otp_tries'] = tries + 1
                remaining = OTP_MAX_TRIES - request.session['otp_tries']
                return JsonResponse({'success': False, 'error': f'Incorrect OTP. {remaining} tries left.'})
    return render(request, 'movies/forgot_password.html')

# Reset password (after OTP)
@csrf_exempt
def reset_password_view(request):
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm = request.POST.get('confirmPassword')
        email = request.session.get('reset_email')
        if not email:
            return JsonResponse({'success': False, 'error': 'Session expired. Please try again.'})
        if not password or not confirm:
            return JsonResponse({'success': False, 'error': 'All fields required.'})
        if password != confirm:
            return JsonResponse({'success': False, 'error': 'Passwords do not match.'})
        if len(password) < 6:
            return JsonResponse({'success': False, 'error': 'Password must be at least 6 characters.'})
        user = UsersData.objects.filter(email=email).first()
        if not user:
            return JsonResponse({'success': False, 'error': 'User not found.'})
        user.set_password(password)
        user.save()
        del request.session['reset_email']
        return JsonResponse({'success': True, 'message': 'Password updated successfully.'})
    return render(request, 'movies/reset_password.html')

# Email verification (local, test OTP 654321)
@csrf_exempt
def verify_email_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        otp = request.POST.get('otp')
        if not email or not otp:
            return JsonResponse({'success': False, 'error': 'All fields required.'})
        if otp == '654321':
            return JsonResponse({'success': True, 'message': 'Email verified successfully.'})
        else:
            return JsonResponse({'success': False, 'error': 'Incorrect OTP.'})
    return render(request, 'movies/verify_email.html')

@custom_login_required
def user_lists(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    lists = user.lists.all().values('id', 'name', 'created_at')
    return JsonResponse({'lists': list(lists)})

@custom_login_required
@require_POST
def create_list(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    name = request.POST.get('name')
    if not name:
        return JsonResponse({'success': False, 'error': 'List name required.'})
    l = user.lists.create(name=name)
    return JsonResponse({'success': True, 'list': {'id': l.id, 'name': l.name, 'created_at': l.created_at}})

@custom_login_required
def list_items(request, list_id):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    l = user.lists.filter(id=list_id).first()
    if not l:
        return JsonResponse({'success': False, 'error': 'List not found.'})
    items = l.items.all().values('id', 'tmdb_id', 'added_at')
    # Fetch movie details for each item
    movies = [fetch_tmdb_movie(item['tmdb_id']) for item in items]
    return JsonResponse({'success': True, 'movies': movies})

@custom_login_required
@require_POST
def add_to_list(request, list_id):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    l = user.lists.filter(id=list_id).first()
    tmdb_id = request.POST.get('tmdb_id')
    if not l or not tmdb_id:
        return JsonResponse({'success': False, 'error': 'List or movie not found.'})
    if l.items.filter(tmdb_id=tmdb_id).exists():
        return JsonResponse({'success': False, 'error': 'Movie already in list.'})
    l.items.create(tmdb_id=tmdb_id)
    return JsonResponse({'success': True})

@custom_login_required
@require_POST
def remove_from_list(request, list_id):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    l = user.lists.filter(id=list_id).first()
    tmdb_id = request.POST.get('tmdb_id')
    if not l or not tmdb_id:
        return JsonResponse({'success': False, 'error': 'List or movie not found.'})
    l.items.filter(tmdb_id=tmdb_id).delete()
    return JsonResponse({'success': True})

def user_watchlist(request):
    user_email = request.session.get('user_email')
    if not user_email:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    # Find user in CSV or database
    user = UsersData.objects.filter(email=user_email).first()
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    try:
        watchlist = user.watchlist
    except UsersData.watchlist.RelatedObjectDoesNotExist:
        watchlist = Watchlist.objects.create(user=user)
    items = watchlist.items.all().values('id', 'tmdb_id', 'added_at')
    movies = [fetch_tmdb_movie(item['tmdb_id']) for item in items]
    return JsonResponse({'success': True, 'movies': movies})

def user_ratings(request):
    user_email = request.session.get('user_email')
    if not user_email:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    user = UsersData.objects.filter(email=user_email).first()
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
    ratings = user.ratings.all().values('tmdb_id', 'rating', 'rated_at')
    movies = []
    for r in ratings:
        m = fetch_tmdb_movie(r['tmdb_id'])
        if m:
            m['rating'] = r['rating']
            m['rated_at'] = r['rated_at']
            movies.append(m)
    return JsonResponse({'success': True, 'movies': movies})

@csrf_exempt
@custom_login_required
@require_POST
def rate_movie(request):
    # Handle both JSON and form data
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
            tmdb_id = data.get('tmdb_id')
            rating = data.get('rating')
            force = data.get('force', False)
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON data.'})
    else:
        tmdb_id = request.POST.get('tmdb_id')
        rating = request.POST.get('rating')
        force = request.POST.get('force', 'false').lower() == 'true'
    
    if not tmdb_id or not rating:
        return JsonResponse({'success': False, 'error': 'Movie id and rating required.'})
    try:
        tmdb_id_int = int(tmdb_id)
        rating_int = int(rating)
        if not (1 <= rating_int <= 10):
            raise ValueError
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Rating must be 1-10 and movie id must be an integer.'})

    user = get_current_user(request)
    if not user:
        return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)

    try:
        # Import models
        from .models import MovieRating, UserMdata, UserWdata
        from django.utils import timezone
        
        # Check if movie is already rated/watched
        existing_watched_count = UserMdata.objects.filter(user=user, movie_id=tmdb_id_int).count()
        existing_rating = MovieRating.objects.filter(user=user, tmdb_id=tmdb_id_int).first()
        
        if (existing_watched_count > 0 or existing_rating) and not force:
            # Movie already rated, ask for confirmation
            if existing_rating:
                existing_rating_value = existing_rating.rating
            else:
                # Get the most recent rating from UserMdata
                recent_entry = UserMdata.objects.filter(user=user, movie_id=tmdb_id_int).order_by('-watched_at').first()
                existing_rating_value = recent_entry.rating if recent_entry else 'Unknown'
            
            return JsonResponse({
                'success': False, 
                'already_rated': True,
                'existing_rating': existing_rating_value,
                'watch_count': existing_watched_count,
                'message': f'You have already rated this movie ({existing_rating_value}/10) and watched it {existing_watched_count} time(s). Do you want to rate it again?'
            })
        
        # Update or create MovieRating (for user ratings) - this maintains uniqueness
        rating_obj, rating_created = MovieRating.objects.update_or_create(
            user=user, 
            tmdb_id=tmdb_id_int, 
            defaults={'rating': rating_int}
        )

        # Create new UserMdata entry (allows multiple entries for re-watches)
        UserMdata.objects.create(
            user=user, 
            movie_id=tmdb_id_int,
            rating=rating_int,
            watched_at=timezone.now()
        )
        
        # Remove from UserWdata (watchlist) if present
        UserWdata.objects.filter(user=user, movie_id=tmdb_id_int).delete()

        new_watch_count = UserMdata.objects.filter(user=user, movie_id=tmdb_id_int).count()
        
        return JsonResponse({
            'success': True, 
            'rating_created': rating_created,
            'watch_count': new_watch_count,
            'message': f'Movie rated successfully! (Watch #{new_watch_count})' if not force else f'Movie rating updated! (Watch #{new_watch_count})'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': f'Database error: {str(e)}'}, status=500)

@csrf_exempt
def api_movies(request):
    try:
        url = f'https://api.themoviedb.org/3/movie/popular?api_key={TMDB_API_KEY}&language=en-US&page=1'
        r = requests.get(url, timeout=5)
        r.raise_for_status()
        data = r.json().get('results', [])
        movies = [{
            'id': m.get('id'),
            'title': m.get('title'),
            'description': m.get('overview', ''),
            'poster': f"https://image.tmdb.org/t/p/w500{m.get('poster_path')}" if m.get('poster_path') else '',
            'rating': m.get('vote_average', 0),
            'release_date': m.get('release_date')
        } for m in data]
        return JsonResponse(movies, safe=False)
    except Exception as e:
        print(f"/api/movies/ error: {e}")
        return JsonResponse({'error': 'Something went wrong'}, status=500)

@csrf_exempt
def api_genres(request):
    try:
        url = f'https://api.themoviedb.org/3/genre/movie/list?api_key={TMDB_API_KEY}&language=en-US'
        r = requests.get(url, timeout=5)
        r.raise_for_status()
        data = r.json().get('genres', [])
        return JsonResponse(data, safe=False)
    except Exception as e:
        print(f"/api/genres/ error: {e}")
        return JsonResponse({'error': 'Something went wrong'}, status=500)

@csrf_exempt
def api_movies_search(request):
    q = request.GET.get('q', '')
    if not q:
        return JsonResponse([], safe=False)
    try:
        url = f'https://api.themoviedb.org/3/search/movie?api_key={TMDB_API_KEY}&language=en-US&query={q}'
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json().get('results', [])
            movies = [{
                'id': m['id'],
                'title': m['title'],
                'poster': f"https://image.tmdb.org/t/p/w500{m['poster_path']}" if m['poster_path'] else '',
                'release_date': m.get('release_date'),
                'description': m.get('overview', ''),
                'rating': m.get('vote_average', 0)
            } for m in data]
            return JsonResponse(movies, safe=False)
        return JsonResponse({'error': 'Failed to search movies'}, status=500)
    except Exception as e:
        return JsonResponse({'error': 'Failed to search movies', 'detail': str(e)}, status=500)

@csrf_exempt
def api_genre_movies(request, genre_id):
    try:
        url = f'https://api.themoviedb.org/3/discover/movie?api_key={TMDB_API_KEY}&with_genres={genre_id}'
        r = requests.get(url, timeout=5)
        r.raise_for_status()
        data = r.json().get('results', [])
        movies = [{
            'id': m.get('id'),
            'title': m.get('title'),
            'description': m.get('overview', ''),
            'poster': f"https://image.tmdb.org/t/p/w500{m.get('poster_path')}" if m.get('poster_path') else '',
            'rating': m.get('vote_average', 0),
            'release_date': m.get('release_date')
        } for m in data]
        return JsonResponse(movies, safe=False)
    except Exception as e:
        print(f"/api/genres/{genre_id}/movies/ error: {e}")
        return JsonResponse({'error': 'Something went wrong'}, status=500)

def contact_view(request):
    return render(request, 'movies/contact.html')

def account_info_page(request):
    return render(request, 'movies/account_info.html')

# Account info view using UsersData
@csrf_exempt
def api_account_info(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    user = UsersData.objects.filter(id=user_id).first()
    if not user:
        return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
    if request.method == 'GET':
        return JsonResponse({'success': True, 'user_id': user.id, 'username': user.username, 'email': user.email, 'pfp': user.pfp})
    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_username = data.get('username', '').strip()
            new_email = data.get('email', '').strip()
            new_password = data.get('password', '')
            if not new_username or not new_email or not new_password:
                return JsonResponse({'success': False, 'error': 'All fields are required.'})
            if UsersData.objects.filter(email=new_email).exclude(id=user.id).exists():
                return JsonResponse({'success': False, 'error': 'Email already in use.'})
            if UsersData.objects.filter(username=new_username).exclude(id=user.id).exists():
                return JsonResponse({'success': False, 'error': 'Username already in use.'})
            user.username = new_username
            user.email = new_email
            user.password = make_password(new_password)
            user.save()
            request.session['user_username'] = new_username
            request.session['user_email'] = new_email
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    else:
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)

# Profile picture update view using UsersData
@csrf_exempt
def api_account_info_pfp(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)
    if 'pfp' not in request.FILES:
        return JsonResponse({'success': False, 'error': 'No file uploaded.'})
    pfp_file = request.FILES['pfp']
    pfp_dir = os.path.join(settings.BASE_DIR, 'assets', 'pfp')
    os.makedirs(pfp_dir, exist_ok=True)
    pfp_path = os.path.join('assets', 'pfp', f'{user_id}.jpg')
    abs_pfp_path = os.path.join(settings.BASE_DIR, pfp_path)
    with open(abs_pfp_path, 'wb+') as dest:
        for chunk in pfp_file.chunks():
            dest.write(chunk)
    user = UsersData.objects.filter(id=user_id).first()
    if user:
        user.pfp = pfp_path
        user.save()
        request.session['user_pfp'] = pfp_path
    return JsonResponse({'success': True, 'pfp': pfp_path})

# API: Add a watched movie with rating (allows re-watches)
@csrf_exempt
def api_add_watched_movie(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)
    try:
        data = json.loads(request.body)
        tmdb_id = data.get('tmdb_id')
        rating = data.get('rating')
        force = data.get('force', False)
        if not tmdb_id or rating is None:
            return JsonResponse({'success': False, 'error': 'Movie id and rating required.'})
        if not isinstance(rating, int) or not (1 <= rating <= 10):
            return JsonResponse({'success': False, 'error': 'Rating must be 1-10.'})
        from .models import UsersData, UserMdata, UserWdata
        user = UsersData.objects.filter(id=user_id).first()
        if not user:
            return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
        
        # Always remove from watchlist if present
        UserWdata.objects.filter(user=user, movie_id=tmdb_id).delete()
        
        # Check if user has already watched this movie
        existing_count = UserMdata.objects.filter(user=user, movie_id=tmdb_id).count()
        
        if existing_count > 0 and not force:
            # Ask for confirmation before adding another entry
            return JsonResponse({
                'success': False, 
                'already_watched': True, 
                'watch_count': existing_count,
                'message': f'You have already logged this movie {existing_count} time(s). Do you want to log it as watched again?'
            })
        
        # Create new watched entry (allows multiple entries for re-watches)
        from django.utils import timezone
        UserMdata.objects.create(
            user=user, 
            movie_id=tmdb_id, 
            rating=rating,
            watched_at=timezone.now()
        )
        
        new_count = UserMdata.objects.filter(user=user, movie_id=tmdb_id).count()
        return JsonResponse({
            'success': True,
            'message': f'Movie logged successfully! (Watch #{new_count})'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

# API: Get all watched movies for current user (including re-watches)
@csrf_exempt
def api_get_user_watched_movies(request):
    user_id = request.session.get('user_id')
    print('DEBUG: api_get_user_watched_movies called, user_id:', user_id)
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    from .models import UsersData, UserMdata
    user = UsersData.objects.filter(id=user_id).first()
    print('DEBUG: user:', user)
    if not user:
        return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
    
    # Get all watched entries (including duplicates/re-watches), ordered by watched_at descending
    watched_entries = UserMdata.objects.filter(user=user).order_by('-watched_at')
    print('DEBUG: UserMdata entries count:', watched_entries.count())
    
    movies = []
    for entry in watched_entries:
        tmdb_id = entry.movie_id
        try:
            r = requests.get(f'https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={TMDB_API_KEY}&language=en-US', timeout=5)
            if r.status_code == 200:
                m = r.json()
                movies.append({
                    'id': m['id'],
                    'title': m['title'],
                    'poster': f"https://image.tmdb.org/t/p/w500{m['poster_path']}" if m['poster_path'] else '',
                    'release_date': m.get('release_date'),
                    'description': m.get('overview', ''),
                    'rating': m.get('vote_average', 0),
                    'user_rating': entry.rating,
                    'watched_at': entry.watched_at,
                    'entry_id': entry.id,  # Include entry ID for potential future operations
                })
        except Exception as e:
            print('DEBUG: TMDB fetch error:', e)
            continue
    print('DEBUG: movies to return:', len(movies))
    return JsonResponse({'success': True, 'movies': movies})

# API: Get overall rating for a movie (average, count)
@csrf_exempt
def api_get_movie_overall_rating(request, tmdb_id):
    from .models import UserMdata
    ratings = UserMdata.objects.filter(movie_id=tmdb_id)
    if not ratings.exists():
        return JsonResponse({'success': True, 'average': None, 'count': 0})
    avg = sum(r.rating for r in ratings) / ratings.count()
    return JsonResponse({'success': True, 'average': round(avg, 2), 'count': ratings.count()})

# API: Remove a watched movie entry
@csrf_exempt
def api_remove_watched_movie(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)
    
    try:
        data = json.loads(request.body)
        entry_id = data.get('entry_id')
        if not entry_id:
            return JsonResponse({'success': False, 'error': 'Entry ID required.'})
        
        from .models import UsersData, UserMdata
        user = UsersData.objects.filter(id=user_id).first()
        if not user:
            return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
        
        # Find and delete the specific watched entry
        watched_entry = UserMdata.objects.filter(user=user, id=entry_id).first()
        if not watched_entry:
            return JsonResponse({'success': False, 'error': 'Watched entry not found.'}, status=404)
        
        # Get movie details before deletion for the response
        movie_id = watched_entry.movie_id
        try:
            r = requests.get(f'https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}&language=en-US', timeout=5)
            movie_title = r.json().get('title', 'Unknown Movie') if r.status_code == 200 else 'Unknown Movie'
        except:
            movie_title = 'Unknown Movie'
        
        # Delete the entry
        watched_entry.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'"{movie_title}" removed from your watched movies.'
        })
        
    except Exception as e:
        print(f'DEBUG: api_remove_watched_movie error: {e}')
        return JsonResponse({'success': False, 'error': str(e)})

# API: Get watchlist for current user
@csrf_exempt
def api_get_watchlist(request):
    user_id = request.session.get('user_id')
    print('DEBUG: api_get_watchlist called, user_id:', user_id)
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    from .models import UsersData, UserWdata
    user = UsersData.objects.filter(id=user_id).first()
    print('DEBUG: user:', user)
    if not user:
        return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
    items = UserWdata.objects.filter(user=user).values('movie_id')
    print('DEBUG: UserWdata items:', list(items))
    movies = []
    for item in items:
        tmdb_id = item['movie_id']
        try:
            r = requests.get(f'https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={TMDB_API_KEY}&language=en-US', timeout=5)
            if r.status_code == 200:
                m = r.json()
                movies.append({
                    'id': m['id'],
                    'title': m['title'],
                    'poster': f"https://image.tmdb.org/t/p/w500{m['poster_path']}" if m['poster_path'] else '',
                    'release_date': m.get('release_date'),
                    'description': m.get('overview', ''),
                    'rating': m.get('vote_average', 0),
                })
        except Exception as e:
            print('DEBUG: TMDB fetch error:', e)
            continue
    print('DEBUG: movies to return:', movies)
    return JsonResponse({'success': True, 'movies': movies})

@csrf_exempt
def api_add_to_watchlist(request):
    print('DEBUG: api_add_to_watchlist called', request.method)
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)
    try:
        data = json.loads(request.body)
        tmdb_id = data.get('tmdb_id')
        if not tmdb_id:
            return JsonResponse({'success': False, 'error': 'Movie id required.'})
        from .models import UsersData, UserWdata
        user = UsersData.objects.filter(id=user_id).first()
        if not user:
            return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
        if UserWdata.objects.filter(user=user, movie_id=tmdb_id).exists():
            return JsonResponse({'success': False, 'error': 'Movie already in watchlist.'})
        UserWdata.objects.create(user=user, movie_id=tmdb_id)
        return JsonResponse({'success': True})
    except Exception as e:
        print('DEBUG: api_add_to_watchlist error:', e)
        return JsonResponse({'success': False, 'error': str(e)})

@csrf_exempt
def api_remove_from_watchlist(request):
    print('DEBUG: api_remove_from_watchlist called', request.method)
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)
    try:
        data = json.loads(request.body)
        tmdb_id = data.get('tmdb_id')
        if not tmdb_id:
            return JsonResponse({'success': False, 'error': 'Movie id required.'})
        from .models import UsersData, UserWdata
        user = UsersData.objects.filter(id=user_id).first()
        if not user:
            return JsonResponse({'success': False, 'error': 'User not found.'}, status=404)
        deleted, _ = UserWdata.objects.filter(user=user, movie_id=tmdb_id).delete()
        if not deleted:
            return JsonResponse({'success': False, 'error': 'Movie not in watchlist.'})
        return JsonResponse({'success': True})
    except Exception as e:
        print('DEBUG: api_remove_from_watchlist error:', e)
        return JsonResponse({'success': False, 'error': str(e)})

# Removed ML dependency for simplicity

@csrf_exempt
def api_recommendations(request):
    """Simple API endpoint for recommendations"""
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'message': 'Authentication required.'}, status=401)
    
    from .models import UsersData, UserMdata
    
    try:
        user = UsersData.objects.filter(id=user_id).first()
        if not user:
            return JsonResponse({'success': False, 'message': 'User not found.'}, status=404)
        
        # Check if user has enough watched movies
        watched_count = UserMdata.objects.filter(user=user).count()
        if watched_count < 5:
            return JsonResponse({
                'success': False, 
                'message': f'Watch at least 5 movies to get recommendations! You have watched {watched_count} movies.'
            })
        
        # Get API-based recommendations
        recommendations = get_api_recommendations(user)
        
        if not recommendations:
            return JsonResponse({'success': False, 'message': 'No recommendations found.'})
        
        return JsonResponse({
            'success': True, 
            'recommendations': recommendations,
            'message': f'Found {len(recommendations)} recommendations based on popular movies!'
        })
        
    except Exception as e:
        print(f"[API RECOMMENDATIONS ERROR] {e}")
        return JsonResponse({'success': False, 'message': 'Failed to generate recommendations.'}, status=500)

def your_movies_page(request):
    if not request.session.get('user_id'):
        return redirect('login')
    return render(request, 'movies/your_movies.html')

def watchlist_page(request):
    if not request.session.get('user_id'):
        return redirect('login')
    return render(request, 'movies/watchlist.html')

def get_movie_details(movie_id):
    """Get complete movie details from TMDB API"""
    try:
        # Get basic movie details
        movie_response = requests.get(
            f'https://api.themoviedb.org/3/movie/{movie_id}',
            params={'api_key': TMDB_API_KEY},
            timeout=5
        )
        
        # Get movie credits (cast and crew)
        credits_response = requests.get(
            f'https://api.themoviedb.org/3/movie/{movie_id}/credits',
            params={'api_key': TMDB_API_KEY},
            timeout=5
        )
        
        if movie_response.status_code == 200:
            movie_data = movie_response.json()
            
            # Extract director and writer from credits
            director = 'N/A'
            writer = 'N/A'
            
            if credits_response.status_code == 200:
                credits_data = credits_response.json()
                crew = credits_data.get('crew', [])
                
                # Find director
                for person in crew:
                    if person.get('job') == 'Director':
                        director = person.get('name', 'N/A')
                        break
                
                # Find writer (screenplay, story, or writer)
                for person in crew:
                    if person.get('job') in ['Screenplay', 'Writer', 'Story']:
                        writer = person.get('name', 'N/A')
                        break
            
            return {
                'id': movie_data['id'],
                'title': movie_data['title'],
                'genres': [g['name'] for g in movie_data.get('genres', [])],
                'rating': round(movie_data.get('vote_average', 0), 1),
                'release_date': movie_data.get('release_date', ''),
                'poster': f"https://image.tmdb.org/t/p/w500{movie_data['poster_path']}" if movie_data.get('poster_path') else 'https://via.placeholder.com/270x350/1e1e1e/bb86fc?text=No+Image',
                'overview': movie_data.get('overview', 'No description available.'),
                'director': director,
                'writer': writer,
                'runtime': f"{movie_data.get('runtime', 0)} min" if movie_data.get('runtime') else 'N/A'
            }
    except Exception as e:
        print(f"[MOVIE DETAILS ERROR] {e}")
        return None

def get_api_recommendations(user):
    """Get recommendations based on user's watched movies using TMDB API"""
    try:
        from .models import UserMdata
        import requests
        import json
        from collections import Counter
        
        # Get user's watched movies with ratings
        user_movies = UserMdata.objects.filter(user=user).values_list('movie_id', 'rating')
        
        if not user_movies:
            return []
        
        watched_ids = set([movie_id for movie_id, _ in user_movies])
        recommended_ids = set()  # Track recommended movies to avoid duplicates
        
        # Get genres from user's watched movies
        user_genres = []
        for movie_id, rating in user_movies:
            if rating and rating >= 7:  # Only consider well-rated movies
                try:
                    # Get movie details to extract genres
                    response = requests.get(
                        f'https://api.themoviedb.org/3/movie/{movie_id}',
                        params={'api_key': TMDB_API_KEY},
                        timeout=5
                    )
                    if response.status_code == 200:
                        movie_data = response.json()
                        for genre in movie_data.get('genres', []):
                            user_genres.append(genre['id'])
                except:
                    continue
        
        # Find most common genres
        if not user_genres:
            # Fallback to popular genres
            genre_ids = [18, 28, 35, 80, 53]  # Drama, Action, Comedy, Crime, Thriller
        else:
            genre_counts = Counter(user_genres)
            genre_ids = [genre_id for genre_id, _ in genre_counts.most_common(3)]
        
        recommendations = []
        
        # Get recommendations from each preferred genre
        for genre_id in genre_ids[:3]:  # Top 3 genres
            try:
                # Try multiple pages to get more variety
                for page in range(1, 4):  # Pages 1, 2, 3
                    response = requests.get(
                        'https://api.themoviedb.org/3/discover/movie',
                        params={
                            'api_key': TMDB_API_KEY,
                            'with_genres': genre_id,
                            'sort_by': 'vote_average.desc',
                            'vote_count.gte': 500,
                            'page': page
                        },
                        timeout=8
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        for movie in data.get('results', []):
                            if (movie['id'] not in watched_ids and 
                                movie['id'] not in recommended_ids and 
                                len(recommendations) < 12):
                                
                                # Get complete movie details
                                movie_details = get_movie_details(movie['id'])
                                if movie_details:
                                    recommendations.append(movie_details)
                                    recommended_ids.add(movie['id'])
                                
                                if len(recommendations) >= 12:
                                    break
                    
                    if len(recommendations) >= 12:
                        break
                        
            except Exception as e:
                print(f"[GENRE RECOMMENDATION ERROR] {e}")
                continue
                
            if len(recommendations) >= 12:
                break
        
        # If still need more recommendations, get popular movies
        if len(recommendations) < 12:
            try:
                for page in range(1, 3):  # Pages 1, 2
                    response = requests.get(
                        'https://api.themoviedb.org/3/movie/popular',
                        params={'api_key': TMDB_API_KEY, 'page': page},
                        timeout=8
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        for movie in data.get('results', []):
                            if (movie['id'] not in watched_ids and 
                                movie['id'] not in recommended_ids and 
                                len(recommendations) < 12):
                                
                                # Get complete movie details
                                movie_details = get_movie_details(movie['id'])
                                if movie_details:
                                    recommendations.append(movie_details)
                                    recommended_ids.add(movie['id'])
                                
                                if len(recommendations) >= 12:
                                    break
                    
                    if len(recommendations) >= 12:
                        break
                            
            except Exception as e:
                print(f"[POPULAR MOVIES ERROR] {e}")
        
        print(f"[DEBUG] Generated {len(recommendations)} unique API-based recommendations")
        return recommendations
        
    except Exception as e:
        print(f"[API RECOMMENDATIONS ERROR] {e}")
        return []


def recommendations_page(request):
    print(f"[DEBUG] Simple recommendations page accessed")
    
    if not request.session.get('user_id'):
        return redirect('login')
    
    user_id = request.session.get('user_id')
    
    try:
        current_user = UsersData.objects.get(id=user_id)
        print(f"[DEBUG] Found user: {current_user.username}")
    except UsersData.DoesNotExist:
        request.session.flush()
        return redirect('login')
    
    from .models import UserMdata
    
    # Get user's watched movies count
    watched_movies_count = UserMdata.objects.filter(user=current_user).count()
    print(f"[DEBUG] User has watched {watched_movies_count} movies")
    
    context = {
        'watched_movies_count': watched_movies_count,
        'min_movies_required': 5,  # Reduced requirement
        'recommendations': [],
        'error': None,
        'ml_used': False,
        'explanation': "Based on your movie preferences and popular movies"
    }
    
    # Check if user has watched enough movies
    if watched_movies_count < 5:
        movies_needed = 5 - watched_movies_count
        context['movies_needed'] = movies_needed
        context['insufficient_data'] = True
        print(f"[DEBUG] Insufficient data, need {movies_needed} more movies")
        return render(request, 'movies/recommendations.html', context)
    
    try:
        # Get API-based recommendations
        recommendations = get_api_recommendations(current_user)
        context['recommendations'] = recommendations
        print(f"[DEBUG] Generated {len(recommendations)} API-based recommendations")
            
    except Exception as e:
        print(f"[RECOMMENDATIONS ERROR] {e}")
        context['error'] = "Sorry, we couldn't generate recommendations right now. Please try again later."
    
    return render(request, 'movies/recommendations.html', context)


# Removed complex ML and API-dependent functions for simplicity

@csrf_exempt
def get_recommendations_api(request):
    """API endpoint to get simple recommendations data"""
    if not request.session.get('user_id'):
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    user_id = request.session.get('user_id')
    
    try:
        current_user = UsersData.objects.get(id=user_id)
    except UsersData.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    
    from .models import UserMdata
    
    try:
        # Get user's watched movies count
        watched_movies_count = UserMdata.objects.filter(user=current_user).count()
        
        if watched_movies_count < 5:  # Reduced requirement
            return JsonResponse({
                'success': False,
                'watched_movies_count': watched_movies_count,
                'movies_needed': 5 - watched_movies_count,
                'message': f'You need to watch {5 - watched_movies_count} more movies to get recommendations.'
            })
        
        # Get API-based recommendations
        recommendations = get_api_recommendations(current_user)
        
        return JsonResponse({
            'success': True,
            'watched_movies_count': watched_movies_count,
            'recommendations': recommendations,
            'ml_used': False,
            'explanation': "Based on your movie preferences and popular movies",
            'total_recommendations': len(recommendations)
        })
        
    except Exception as e:
        print(f"[RECOMMENDATIONS API ERROR] {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': 'Failed to generate recommendations. Please try again later.'
        }, status=500)


@csrf_exempt
def get_movies_by_genre(request, genre_id):
    try:
        url = f'https://api.themoviedb.org/3/discover/movie?api_key={TMDB_API_KEY}&language=en-US&with_genres={genre_id}&sort_by=popularity.desc&page=1'
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()

        movies = []
        for m in data.get('results', []):
            movies.append({
                'id': m.get('id'),
                'title': m.get('title'),
                'description': m.get('overview'),
                'poster': f"https://image.tmdb.org/t/p/w500{m.get('poster_path')}" if m.get('poster_path') else '',
                'rating': m.get('vote_average'),
                'release_date': m.get('release_date'),
            })

        return JsonResponse(movies, safe=False)
    except Exception as e:
        print(f"[TMDB GENRE API ERROR] {e}")
        return JsonResponse({'error': 'Failed to fetch movies for genre'}, status=500)


# Secure proxy for movie details to avoid exposing TMDB key in frontend
@csrf_exempt
def api_movie_detail(request, tmdb_id):
    try:
        r = requests.get(
            f'https://api.themoviedb.org/3/movie/{tmdb_id}',
            params={'api_key': TMDB_API_KEY, 'language': 'en-US'},
            timeout=5
        )
        if r.status_code != 200:
            return JsonResponse({'error': 'Failed to fetch movie details'}, status=r.status_code)
        m = r.json()
        return JsonResponse({
            'id': m.get('id'),
            'title': m.get('title'),
            'poster_path': m.get('poster_path'),
            'release_date': m.get('release_date'),
            'overview': m.get('overview'),
            'vote_average': m.get('vote_average'),
            'genres': m.get('genres', [])
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
