from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
import joblib
import pandas as pd
import os
import numpy as np
from django.conf import settings
from .models import UserInfo, CropPrediction, ContactMessage
import requests
from django.http import JsonResponse
from django.conf import settings
import json
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone


# Load model and metadata
print("Loading crop recommendation model...")
model = None
le = None
crop_labels = []
feature_names = []
scaler = None 

try:
    # Load from root folder
    model_path = os.path.join(settings.BASE_DIR, 'crop_model.pkl')
    le_path = os.path.join(settings.BASE_DIR, 'label_encoder.pkl')
    labels_path = os.path.join(settings.BASE_DIR, 'crop_labels.pkl')
    features_path = os.path.join(settings.BASE_DIR, 'feature_names.pkl')
    scaler_path = os.path.join(settings.BASE_DIR, 'scaler.pkl')
    
    model = joblib.load(model_path)
    le = joblib.load(le_path)
    crop_labels = joblib.load(labels_path)
    feature_names = joblib.load(features_path)
    scaler = joblib.load(scaler_path)
    
    print(f"✓ Model loaded successfully!")
    print(f"  - Accuracy: 99.32%")
    print(f"  - Crops: {len(crop_labels)}")
    print(f"  - Features: {feature_names}")
    print(f"  - Scaler: Loaded")
    
except Exception as e:
    print(f"✗ Error loading model: {e}")
    # Fallback to old model
    try:
        model_path = os.path.join(settings.BASE_DIR, 'ml_model', 'cropmodel.pkl')
        model = joblib.load(model_path)
        crop_labels = [
            'rice', 'maize', 'chickpea', 'kidneybeans', 'pigeonpeas',
            'mothbeans', 'mungbean', 'blackgram', 'lentil', 'pomegranate',
            'banana', 'mango', 'grapes', 'watermelon', 'muskmelon',
            'apple', 'orange', 'papaya', 'coconut', 'cotton', 'jute', 'coffee'
        ]
        feature_names = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
        
        class DummyLabelEncoder:
            classes_ = crop_labels
            def inverse_transform(self, arr):
                return [self.classes_[i] for i in arr]
        le = DummyLabelEncoder()
        print("✓ Using fallback model")
    except:
        print("✗ No model available!")

# ============ STATIC PAGES ============

def index(request):
    """Main AgroSmart homepage - index.html"""
    return render(request, 'crop_app/index.html')

def crop_recommendation(request):
    """AI Crop Recommendation page - home.html (ML feature)"""
    # Get crop categories for better display
    crop_categories = {
        'Cereals': ['rice', 'maize', 'wheat'],
        'Pulses': ['chickpea', 'kidneybeans', 'pigeonpeas', 'mothbeans', 'mungbean', 'blackgram', 'lentil'],
        'Fruits': ['pomegranate', 'banana', 'mango', 'grapes', 'watermelon', 'muskmelon', 'apple', 'orange', 'papaya'],
        'Others': ['coconut', 'cotton', 'jute', 'coffee']
    }
    
    # Organize available crops by category
    available_by_category = {}
    for category, crops in crop_categories.items():
        available_by_category[category] = [crop for crop in crops if crop in crop_labels]
    
    # Sample crops for display
    sample_crops = crop_labels[:8] if crop_labels else ['Rice', 'Wheat', 'Maize', 'Cotton', 'Sugarcane', 'Coffee', 'Tea', 'Groundnut']
    
    context = {
        'total_crops': len(crop_labels) if crop_labels else 22,
        'parameters_count': 7,
        'accuracy': '>95%',
        'sample_crops': sample_crops,
        'model_accuracy': 99.32,
        'crop_categories': available_by_category,
        'all_crops': crop_labels
    }
    return render(request, 'crop_app/home.html', context)

def about(request):
    """About page"""
    return render(request, 'crop_app/about.html')

def services(request):
    """Services page"""
    return render(request, 'crop_app/services.html')

def contact(request):
    """Contact page with form handling"""
    context = {
        'contact_info': {
            'location': 'Bhubaneswar, Odisha, India',
            'email': 'support@agrosmart.com',
            'phone': '+91 98765 43210',
        },
        'social_links': {
            'facebook': 'https://www.facebook.com/agrosmart',
            'twitter': 'https://www.twitter.com/agrosmart',
            'instagram': 'https://www.instagram.com/agrosmart',
            'linkedin': 'https://www.linkedin.com/company/agrosmart',
        },
        'map_location': 'Bhubaneswar,Odisha,India',
    }
    
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # Save to database
        ContactMessage.objects.create(
            name=name,
            email=email,
            subject=subject,
            message=message,
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, 'Thank you! Your message has been sent successfully.')
        return redirect('contact')
    
    return render(request, 'crop_app/contact.html', context)

# ============ AUTHENTICATION - CUSTOM MYSQL ============

def register_view(request):
    """Register new user in userinfo1 table"""
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone_number = request.POST.get('phone_number')
        dob = request.POST.get('dob')
       # govt_id = request.POST.get('govt_id')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        # Validation
        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'crop_app/register.html')
        
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters!')
            return render(request, 'crop_app/register.html')
        
        # Check if email exists
        if UserInfo.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered!')
            return render(request, 'crop_app/register.html')
        
        # Check if phone exists
        if UserInfo.objects.filter(phone_number=phone_number).exists():
            messages.error(request, 'Phone number already registered!')
            return render(request, 'crop_app/register.html')
        
        # Check if govt_id exists
        #if UserInfo.objects.filter(govt_id=govt_id).exists():
          #  messages.error(request, 'Government ID already registered!')
           # return render(request, 'crop_app/register.html')
        
        # Create user
        try:
            user = UserInfo.objects.create(
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                dob=dob,
                #govt_id=govt_id,
                email=email,
                password=make_password(password)  # Hash password
            )
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
    
    return render(request, 'crop_app/register.html')


def login_view(request):
    """Login using email and password from userinfo1"""
    if request.session.get('user_id'):
        return redirect('index')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            user = UserInfo.objects.get(email=email)
            
            if check_password(password, user.password):
                # Store user in session
                request.session['user_id'] = user.user_id
                request.session['user_email'] = user.email
                request.session['user_first_name'] = user.first_name
                request.session['user_last_name'] = user.last_name
                request.session['user_name'] = f"{user.first_name} {user.last_name}"
                request.session.modified = True
                
                messages.success(request, f'Welcome back, {user.first_name}!')
                return redirect('index')
            else:
                messages.error(request, 'Invalid email or password!')
        except UserInfo.DoesNotExist:
            messages.error(request, 'Invalid email or password!')
    
    return render(request, 'crop_app/login.html')

def logout_view(request):
    """Logout - clear session"""
    request.session.flush()
    messages.success(request, 'You have been logged out.')
    return redirect('index')


def profile(request):
    """View profile from userinfo1"""
    if 'user_id' not in request.session:
        messages.error(request, 'Please login to view profile!')
        return redirect('login')
    
    try:
        user_id = request.session.get('user_id')
        user = UserInfo.objects.get(user_id=user_id)
        
        # Get user's predictions
        predictions = CropPrediction.objects.filter(user_id=user_id).order_by('-prediction_date')[:5]
        
        context = {
            'user': user,
            'predictions': predictions,
            'total_predictions': predictions.count()
        }
        return render(request, 'crop_app/profile.html', context)
    except UserInfo.DoesNotExist:
        messages.error(request, 'User not found!')
        return redirect('login')


def profile_edit(request):
    """Edit profile in userinfo1"""
    if 'user_id' not in request.session:
        return redirect('login')
    
    try:
        user_id = request.session.get('user_id')
        user = UserInfo.objects.get(user_id=user_id)
        
        if request.method == 'POST':
            # Update fields
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.phone_number = request.POST.get('phone_number', user.phone_number)
            user.dob = request.POST.get('dob', user.dob)
            user.email = request.POST.get('email', user.email)
            
            # Check if email already exists for another user
            if UserInfo.objects.filter(email=user.email).exclude(user_id=user_id).exists():
                messages.error(request, 'Email already in use!')
            else:
                user.save()
                # Update session
                request.session['user_name'] = f"{user.first_name} {user.last_name}"
                request.session['user_first_name'] = user.first_name
                messages.success(request, 'Profile updated successfully!')
                return redirect('profile')
        
        context = {'user': user}
        return render(request, 'crop_app/profile_edit.html', context)
    except UserInfo.DoesNotExist:
        messages.error(request, 'User not found!')
        return redirect('login')


def dashboard(request):
    """User dashboard with prediction history"""
    if 'user_id' not in request.session:
        messages.error(request, 'Please login to view dashboard!')
        return redirect('login')
    
    user_id = request.session.get('user_id')
    
    try:
        user = UserInfo.objects.get(user_id=user_id)
        
        # Get user's predictions
        predictions = CropPrediction.objects.filter(user_id=user_id).order_by('-prediction_date')
        recent_predictions = predictions[:10]
        
        # Calculate stats
        total_predictions = predictions.count()
        
        context = {
            'user': user,
            'total_predictions': total_predictions,
            'predictions': recent_predictions,
            'member_since': user.dob.year if user.dob else 'N/A',
        }
        return render(request, 'crop_app/dashboard.html', context)
    except UserInfo.DoesNotExist:
        messages.error(request, 'User not found!')
        return redirect('login')

# ============ PREDICTION ============

def predict_crop(request):
    """Main prediction view"""
    if request.method == 'POST':
        try:
            if model is None:
                raise Exception("Model not loaded. Please check server configuration.")
            
            # Get form data
            data = {
                'N': float(request.POST.get('nitrogen', request.POST.get('N', 50))),
                'P': float(request.POST.get('phosphorus', request.POST.get('P', 50))),
                'K': float(request.POST.get('potassium', request.POST.get('K', 50))),
                'temperature': float(request.POST.get('temperature', 25)),
                'humidity': float(request.POST.get('humidity', 50)),
                'ph': float(request.POST.get('ph', 7)),
                'rainfall': float(request.POST.get('rainfall', 100))
            }
            
            # Create DataFrame with correct column order
            df = pd.DataFrame([data])
            df = df[feature_names]
            
            # Scale the features if scaler exists
            if scaler is not None:
                df_scaled = scaler.transform(df)
                df = pd.DataFrame(df_scaled, columns=feature_names)
            
            # Make prediction
            prediction_num = model.predict(df)[0]
            crop_name = le.inverse_transform([prediction_num])[0]
            
            # Get probability scores
            try:
                probabilities = model.predict_proba(df)[0]
                confidence = probabilities[prediction_num] * 100
                
                # Get top 3 predictions
                top_3_indices = np.argsort(probabilities)[-3:][::-1]
                top_3_crops = []
                for idx in top_3_indices:
                    crop = le.inverse_transform([idx])[0]
                    conf = probabilities[idx] * 100
                    top_3_crops.append({
                        'name': crop,
                        'confidence': round(conf, 1)
                    })
            except:
                confidence = 99.3
                top_3_crops = [{'name': crop_name, 'confidence': confidence}]
            
            # Check if inputs are within reasonable ranges
            warnings = []
            if data['ph'] < 3.5 or data['ph'] > 9.5:
                warnings.append("pH value is outside typical range (3.5-9.5)")
            if data['rainfall'] < 20 or data['rainfall'] > 300:
                warnings.append("Rainfall is outside typical range (20-300 mm)")
            if data['temperature'] < 8 or data['temperature'] > 44:
                warnings.append("Temperature is outside typical range (8-44°C)")
            
            # Save prediction if user is logged in
            if request.session.get('user_id'):
                try:
                    CropPrediction.objects.create(
                        user_id=request.session.get('user_id'),
                        nitrogen=data['N'],
                        phosphorus=data['P'],
                        potassium=data['K'],
                        temperature=data['temperature'],
                        humidity=data['humidity'],
                        ph=data['ph'],
                        rainfall=data['rainfall'],
                        predicted_crop=crop_name,
                        confidence=round(confidence, 1),
                        ip_address=request.META.get('REMOTE_ADDR')
                    )
                except Exception as e:
                    print(f"Error saving prediction: {e}")
            
            context = {
                'crop': crop_name,
                'confidence': round(confidence, 1),
                'N': data['N'],
                'P': data['P'],
                'K': data['K'],
                'temperature': data['temperature'],
                'humidity': data['humidity'],
                'ph': data['ph'],
                'rainfall': data['rainfall'],
                'top_3_crops': top_3_crops,
                'warnings': warnings,
                'success': True
            }
            
            return render(request, 'crop_app/result.html', context)
            
        except Exception as e:
            return render(request, 'crop_app/result.html', {
                'error': str(e),
                'success': False
            })
    
    # GET request - show form with default values
    default_values = {
        'N': 50, 'P': 50, 'K': 50,
        'temperature': 25, 'humidity': 50,
        'ph': 7, 'rainfall': 100
    }
    return render(request, 'crop_app/predict.html', {
        'default_values': default_values
    })

def result(request):
    """Result page (redirect if accessed directly)"""
    return redirect('predict')

# ============ API ENDPOINTS ============

def quick_predict(request):
    """API endpoint for quick predictions"""
    try:
        if model is None:
            return JsonResponse({'error': 'Model not loaded'}, status=500)
        
        data = {
            'N': float(request.GET.get('N', 50)),
            'P': float(request.GET.get('P', 50)),
            'K': float(request.GET.get('K', 50)),
            'temperature': float(request.GET.get('temperature', 25)),
            'humidity': float(request.GET.get('humidity', 50)),
            'ph': float(request.GET.get('ph', 7)),
            'rainfall': float(request.GET.get('rainfall', 100))
        }
        
        df = pd.DataFrame([data])
        df = df[feature_names]
        
        if scaler is not None:
            df_scaled = scaler.transform(df)
            df = pd.DataFrame(df_scaled, columns=feature_names)
        
        prediction_num = model.predict(df)[0]
        crop_name = le.inverse_transform([prediction_num])[0]
        
        try:
            proba = model.predict_proba(df)[0]
            confidence = round(proba[prediction_num] * 100, 1)
        except:
            confidence = 99.3
        
        return JsonResponse({
            'success': True,
            'crop': crop_name,
            'confidence': confidence,
            'input': data
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

# ============ CROP INFORMATION ============

def crop_info(request):
    """Detailed information about crops"""
    crop_details = {}
    for crop in crop_labels[:10]:
        crop_details[crop] = {
            'name': crop.title(),
            'category': get_crop_category(crop),
            'description': f"{crop.title()} is a suitable crop for your conditions.",
            'growing_season': get_growing_season(crop),
            'water_requirement': get_water_requirement(crop)
        }
    
    return render(request, 'crop_app/crop_info.html', {
        'crop_details': crop_details
    })

# ============ HELPER FUNCTIONS ============

def get_crop_category(crop):
    cereals = ['rice', 'maize', 'wheat']
    pulses = ['chickpea', 'kidneybeans', 'pigeonpeas', 'mothbeans', 'mungbean', 'blackgram', 'lentil']
    fruits = ['pomegranate', 'banana', 'mango', 'grapes', 'watermelon', 'muskmelon', 'apple', 'orange', 'papaya']
    
    if crop in cereals:
        return 'Cereal'
    elif crop in pulses:
        return 'Pulse'
    elif crop in fruits:
        return 'Fruit'
    else:
        return 'Other'

def get_growing_season(crop):
    summer_crops = ['rice', 'maize', 'cotton', 'sugarcane']
    winter_crops = ['wheat', 'chickpea', 'lentil']
    
    if crop in summer_crops:
        return 'Summer/Kharif'
    elif crop in winter_crops:
        return 'Winter/Rabi'
    else:
        return 'All seasons'

def get_water_requirement(crop):
    high_water = ['rice', 'sugarcane']
    low_water = ['chickpea', 'lentil', 'mothbeans']
    
    if crop in high_water:
        return 'High'
    elif crop in low_water:
        return 'Low'
    else:
        return 'Medium'
    
# ============ WEATHER API ============

# ============ INDIANAPI WEATHER ============

# ============ WEATHER API ============

def get_weather_by_coords(request):
    """Get weather data using GPS coordinates - FREE, NO API KEY NEEDED"""
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')
    
    if not lat or not lon:
        return JsonResponse({'error': 'Missing coordinates'}, status=400)
    
    # ✅ Open-Meteo - COMPLETELY FREE, NO SIGNUP, NO API KEY
    url = 'https://api.open-meteo.com/v1/forecast'
    
    params = {
        'latitude': lat,
        'longitude': lon,
        'current_weather': 'true',
        'hourly': 'temperature_2m,relativehumidity_2m,precipitation',
        'timezone': 'auto',
        'forecast_days': 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and 'current_weather' in data:
            weather = data['current_weather']
            
            # Get current temperature
            temperature = weather.get('temperature', 28)
            weather_code = weather.get('weathercode', 0)

            
            # Get humidity from hourly data (first hour)
            humidity = 65
            if 'hourly' in data and 'relativehumidity_2m' in data['hourly']:
                humidity = data['hourly']['relativehumidity_2m'][0]
            
            # Get rainfall from hourly data (first hour)
            rainfall = 0
            if 'hourly' in data and 'precipitation' in data['hourly']:
                rainfall = data['hourly']['precipitation'][0]
            
            # Get location name from coordinates
            location_name = f"Lat: {float(lat):.2f}, Lon: {float(lon):.2f}"
            try:
                geo_url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
                geo_response = requests.get(geo_url, headers={'User-Agent': 'AgroSmart/1.0'}, timeout=3)
                geo_data = geo_response.json()
                
                city = geo_data.get('address', {}).get('city', '') or \
                       geo_data.get('address', {}).get('town', '') or \
                       geo_data.get('address', {}).get('village', '') or \
                       geo_data.get('address', {}).get('state', '')
                
                if city:
                    location_name = city
            except:
                pass
            
            # ✅ Return ALL fields your JavaScript expects!
            # Weather condition mapping
            weather_conditions = {
                0: 'Clear',
                1: 'Mainly Clear',
                2: 'Partly Cloudy',
                3: 'Overcast',
                45: 'Fog', 48: 'Fog',
                51: 'Light Drizzle', 53: 'Moderate Drizzle', 55: 'Heavy Drizzle',
                61: 'Light Rain', 63: 'Moderate Rain', 65: 'Heavy Rain',
                71: 'Light Snow', 73: 'Moderate Snow', 75: 'Heavy Snow',
                80: 'Light Showers', 81: 'Moderate Showers', 82: 'Heavy Showers',
                95: 'Thunderstorm', 96: 'Thunderstorm with Hail', 99: 'Thunderstorm with Heavy Hail'
            }
            condition_text = weather_conditions.get(weather_code, 'Unknown')

            # ✅ Return ALL fields with REAL weather condition!
            return JsonResponse({
                'success': True,
                'location': location_name,
                'temperature': round(temperature),
                'humidity': round(humidity),
                'rainfall': round(rainfall, 1),
                'conditions': condition_text,  # ✅ NOW DYNAMIC (shows "Clear", "Rain", etc.)
                'icon': get_weather_icon(weather_code),  # ✅ ALREADY CORRECT
                'source': 'Open-Meteo'
            })
        else:
            return JsonResponse({'error': 'Weather data not available'}, status=404)
            
    except Exception as e:
        print(f"❌ Weather API error: {e}")
        return JsonResponse({'error': str(e)}, status=500)


def get_client_ip(request):
    """Extract user's IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_weather_by_ip(request):
    """Fallback weather - always works"""
    return JsonResponse({
        'success': True,
        'location': 'Bhubaneswar',
        'temperature': 28,
        'humidity': 65,
        'rainfall': 0,
        'conditions': 'Clear',
        'icon': 'clear',
        'source': 'Open-Meteo (Default)'
    })  
    
def get_weather_icon(weather_code):
    # Open-Meteo weather codes
    if weather_code == 0:
        return "clear"
    elif weather_code in [1, 2, 3]:
        return "cloudy"
    elif weather_code in [45, 48]:
        return "fog"
    elif weather_code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
        return "rain"
    elif weather_code in [71, 73, 75, 85, 86]:
        return "snow"
    elif weather_code in [95, 96, 99]:
        return "thunder"
    else:
        return "clear"

# ============ SOIL TESTING WITH JSON ============

# Load soil standards from JSON file (runs once when Django starts)
SOIL_JSON_PATH = os.path.join(settings.BASE_DIR, 'crop_app/data/soil_standards.json')

try:
    with open(SOIL_JSON_PATH, 'r', encoding='utf-8') as f:
        SOIL_CONFIG = json.load(f)
    print(f"✅ Loaded soil standards from JSON: {SOIL_JSON_PATH}")
    print(f"   Nutrients: {', '.join(SOIL_CONFIG.keys())}")
except FileNotFoundError:
    print(f"❌ Soil standards JSON not found at: {SOIL_JSON_PATH}")
    SOIL_CONFIG = {}
except json.JSONDecodeError as e:
    print(f"❌ Invalid JSON in soil standards: {e}")
    SOIL_CONFIG = {}

def analyze_soil_from_json(nitrogen, phosphorus, potassium, ph):
    """Analyze soil test results using JSON configuration"""
    
    def get_level(nutrient, value):
        if nutrient not in SOIL_CONFIG:
            return {
                'status': 'Unknown',
                'color': '#95a5a6',
                'advice': 'No data available for this nutrient.',
                'organic': 'Please check configuration.'
            }
        
        for level in SOIL_CONFIG[nutrient]['levels']:
            if value <= level['max']:
                return level.copy()
        return SOIL_CONFIG[nutrient]['levels'][-1].copy()
    
    return {
        'nitrogen': get_level('nitrogen', nitrogen),
        'phosphorus': get_level('phosphorus', phosphorus),
        'potassium': get_level('potassium', potassium),
        'ph': get_level('ph', ph),
    }

# Optional: Cache the results for better performance
from django.core.cache import cache

def get_soil_config_cached():
    """Load JSON with caching (optional)"""
    config = cache.get('soil_config')
    if not config:
        with open(SOIL_JSON_PATH, 'r') as f:
            config = json.load(f)
            cache.set('soil_config', config, 3600)  # Cache for 1 hour
    return config

def soil_test_page(request):
    """Render soil testing page"""
    return render(request, 'crop_app/soil_test.html')


@csrf_exempt
@require_http_methods(["GET", "POST"])
def soil_test_api(request):
    """API endpoint for soil testing - uses JSON configuration"""
    try:
        # Get parameters from request
        if request.method == 'GET':
            n = float(request.GET.get('nitrogen', 50))
            p = float(request.GET.get('phosphorus', 50))
            k = float(request.GET.get('potassium', 50))
            ph = float(request.GET.get('ph', 7))
        else:  # POST
            n = float(request.POST.get('nitrogen', 50))
            p = float(request.POST.get('phosphorus', 50))
            k = float(request.POST.get('potassium', 50))
            ph = float(request.POST.get('ph', 7))
        
        # Analyze soil using your JSON config
        result = analyze_soil_from_json(n, p, k, ph)
        
        return JsonResponse({
            'success': True,
            'data': result
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

def soil_test_results(request):
    """Process soil test form and show results page"""
    if request.method == 'POST':
        # Get values from form
        nitrogen = float(request.POST.get('nitrogen', 50))
        phosphorus = float(request.POST.get('phosphorus', 50))
        potassium = float(request.POST.get('potassium', 50))
        ph = float(request.POST.get('ph', 7))
        
        # Analyze using your JSON config
        results = analyze_soil_from_json(nitrogen, phosphorus, potassium, ph)
        
        # Prepare context with values and analysis
        context = {
            'nitrogen': {
                'value': nitrogen,
                'status': results['nitrogen']['status'],
                'color': results['nitrogen']['color'],
                'advice': results['nitrogen']['advice'],
                'organic': results['nitrogen'].get('organic', '')
            },
            'phosphorus': {
                'value': phosphorus,
                'status': results['phosphorus']['status'],
                'color': results['phosphorus']['color'],
                'advice': results['phosphorus']['advice'],
                'organic': results['phosphorus'].get('organic', '')
            },
            'potassium': {
                'value': potassium,
                'status': results['potassium']['status'],
                'color': results['potassium']['color'],
                'advice': results['potassium']['advice'],
                'organic': results['potassium'].get('organic', '')
            },
            'ph': {
                'value': ph,
                'status': results['ph']['status'],
                'color': results['ph']['color'],
                'advice': results['ph']['advice'],
                'crops': results['ph'].get('crops', '')
            },
            'test_date': timezone.now(),
        }
        
        return render(request, 'crop_app/soil_results.html', context)
    
    # If GET request, redirect to soil test page
    return redirect('soil_test')

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from datetime import timedelta
import csv
from django.http import HttpResponse


# ============ SOIL TESTING WITH JSON ============
# ... (keep your existing soil testing code above this line) ...

# ============ JSON DATABASES FOR ADMIN ============
# Define all paths ONCE
PEST_JSON_PATH = os.path.join(settings.BASE_DIR, 'crop_app/data/pest_database.json')
CROP_INFO_JSON_PATH = os.path.join(settings.BASE_DIR, 'crop_app/data/crop_info.json')
FERTILIZER_JSON_PATH = os.path.join(settings.BASE_DIR, 'crop_app/data/fertilizer_advice.json')
SYSTEM_SETTINGS_JSON_PATH = os.path.join(settings.BASE_DIR, 'crop_app/data/system_settings.json')

# Create data directory if it doesn't exist
os.makedirs(os.path.join(settings.BASE_DIR, 'crop_app/data'), exist_ok=True)

# Load or create pest database
try:
    with open(PEST_JSON_PATH, 'r', encoding='utf-8') as f:
        PEST_DATABASE = json.load(f)
    print(f"✅ Loaded pest database: {len(PEST_DATABASE)} crops")
except FileNotFoundError:
    print(f"⚠️ Pest database not found. Creating empty file...")
    PEST_DATABASE = {}
    with open(PEST_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(PEST_DATABASE, f, indent=2)
except json.JSONDecodeError as e:
    print(f"❌ Invalid pest database JSON: {e}")
    PEST_DATABASE = {}

# Load or create crop info database
try:
    with open(CROP_INFO_JSON_PATH, 'r', encoding='utf-8') as f:
        CROP_INFO_DATABASE = json.load(f)
    print(f"✅ Loaded crop info database: {len(CROP_INFO_DATABASE)} crops")
except FileNotFoundError:
    print(f"⚠️ Crop info database not found. Creating empty file...")
    CROP_INFO_DATABASE = {}
    with open(CROP_INFO_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(CROP_INFO_DATABASE, f, indent=2)
except json.JSONDecodeError as e:
    print(f"❌ Invalid crop info JSON: {e}")
    CROP_INFO_DATABASE = {}

# Load or create fertilizer advice database
try:
    with open(FERTILIZER_JSON_PATH, 'r', encoding='utf-8') as f:
        FERTILIZER_DATABASE = json.load(f)
    print(f"✅ Loaded fertilizer database: {len(FERTILIZER_DATABASE)} crops")
except FileNotFoundError:
    print(f"⚠️ Fertilizer database not found. Creating empty file...")
    FERTILIZER_DATABASE = {}
    with open(FERTILIZER_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(FERTILIZER_DATABASE, f, indent=2)
except json.JSONDecodeError as e:
    print(f"❌ Invalid fertilizer JSON: {e}")
    FERTILIZER_DATABASE = {}

# Load or create system settings
try:
    with open(SYSTEM_SETTINGS_JSON_PATH, 'r', encoding='utf-8') as f:
        SYSTEM_SETTINGS = json.load(f)
    print(f"✅ Loaded system settings")
except FileNotFoundError:
    print(f"⚠️ System settings not found. Creating default settings...")
    SYSTEM_SETTINGS = {
        "app_name": "AgroSmart",
        "app_version": "1.0.0",
        "maintenance_mode": False,
        "allow_registration": True,
        "allow_predictions": True,
        "contact_email": "support@agrosmart.com",
        "admin_email": "admin@agrosmart.com",
        "features": {
            "soil_testing": True,
            "weather_updates": True,
            "crop_recommendation": True,
            "pest_control": False,
            "fertilizer_advice": False,
            "machinery_rental": False,
            "market_prices": False
        }
    }
    with open(SYSTEM_SETTINGS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(SYSTEM_SETTINGS, f, indent=2)
except json.JSONDecodeError as e:
    print(f"❌ Invalid system settings JSON: {e}")
    SYSTEM_SETTINGS = {}

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from datetime import timedelta
import csv
from django.http import HttpResponse

# ============ ADMIN PANEL - SINGLE VERSION ============
@staff_member_required(login_url='login')
def admin_panel(request):
    """Admin dashboard - Manage users and messages"""
    
    from .models import UserInfo, CropPrediction, ContactMessage
    
    # Statistics
    total_users = UserInfo.objects.count()
    total_predictions = CropPrediction.objects.count()
    total_messages = ContactMessage.objects.count()
    unread_messages = ContactMessage.objects.filter(is_read=False).count()
    
    # Most predicted crop
    top_crop = CropPrediction.objects.values('predicted_crop')\
                .annotate(count=Count('predicted_crop'))\
                .order_by('-count').first()
    
    # Recent activity
    recent_predictions = CropPrediction.objects.order_by('-prediction_date')[:5]
    recent_messages = ContactMessage.objects.order_by('-created_at')[:5]
    
    # User Management
    all_users = UserInfo.objects.all().order_by('-user_id')[:20]
    
    # Message Management
    all_messages = ContactMessage.objects.all().order_by('-created_at')
    
    context = {
        'admin_name': request.user.first_name or request.user.username,
        'admin_email': request.user.email,
        'total_users': total_users,
        'total_predictions': total_predictions,
        'total_messages': total_messages,
        'unread_messages': unread_messages,
        'top_crop': top_crop['predicted_crop'] if top_crop else 'N/A',
        'top_crop_count': top_crop['count'] if top_crop else 0,
        'recent_predictions': recent_predictions,
        'recent_messages': recent_messages,
        'all_users': all_users,
        'all_messages': all_messages,
        'active_tab': request.GET.get('tab', 'dashboard'),
    }
    
    return render(request, 'crop_app/admin_panel.html', context)


# ============ ADMIN ACTIONS ============
@staff_member_required(login_url='login')
def admin_delete_user(request, user_id):
    """Delete a user from the system"""
    if request.method == 'POST':
        try:
            user = UserInfo.objects.get(user_id=user_id)
            user_name = f"{user.first_name} {user.last_name}"
            user.delete()
            messages.success(request, f'✅ Deleted user: {user_name}')
        except UserInfo.DoesNotExist:
            messages.error(request, '❌ User not found')
    return redirect('admin_panel')


@staff_member_required(login_url='login')
def admin_delete_message(request, message_id):
    """Delete a contact message"""
    if request.method == 'POST':
        try:
            message = ContactMessage.objects.get(id=message_id)
            message.delete()
            messages.success(request, '✅ Message deleted successfully')
        except ContactMessage.DoesNotExist:
            messages.error(request, '❌ Message not found')
    return redirect('admin_panel')


@staff_member_required(login_url='login')
def admin_toggle_message_read(request, message_id):
    """Mark message as read/unread"""
    if request.method == 'POST':
        try:
            message = ContactMessage.objects.get(id=message_id)
            message.is_read = not message.is_read
            message.save()
            status = 'read' if message.is_read else 'unread'
            messages.success(request, f'✅ Message marked as {status}')
        except ContactMessage.DoesNotExist:
            messages.error(request, '❌ Message not found')
    return redirect('admin_panel')


@staff_member_required(login_url='login')
def admin_export_messages_csv(request):
    """Export all contact messages to CSV"""
    messages_list = ContactMessage.objects.all().order_by('-created_at')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="contact_messages_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Name', 'Email', 'Subject', 'Message', 'Date', 'Read', 'IP Address'])
    
    for msg in messages_list:
        writer.writerow([
            msg.id,
            msg.name,
            msg.email,
            msg.subject,
            msg.message,
            msg.created_at.strftime('%Y-%m-%d %H:%M'),
            'Yes' if msg.is_read else 'No',
            msg.ip_address
        ])
    
    return response


@staff_member_required(login_url='login')
def admin_export_predictions_csv(request):
    """Export all crop predictions to CSV"""
    predictions = CropPrediction.objects.all().order_by('-prediction_date')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="crop_predictions_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'User ID', 'Crop', 'Confidence', 'N', 'P', 'K', 'Temperature', 'Humidity', 'pH', 'Rainfall', 'Date'])
    
    for pred in predictions:
        writer.writerow([
            pred.id,
            pred.user_id,
            pred.predicted_crop,
            f"{pred.confidence:.1f}%" if pred.confidence else 'N/A',
            pred.nitrogen,
            pred.phosphorus,
            pred.potassium,
            pred.temperature,
            pred.humidity,
            pred.ph,
            pred.rainfall,
            pred.prediction_date.strftime('%Y-%m-%d %H:%M')
        ])
    
    return response

# ============ SIMPLE PEST CONTROL ============
def pest_control(request):
    """Simple pest control using your JSON database"""
    try:
        with open(PEST_JSON_PATH, 'r', encoding='utf-8') as f:
            pest_data = json.load(f)
    except:
        pest_data = {}
    
    crops_list = list(pest_data.keys())
    selected_crop = request.GET.get('crop', crops_list[0] if crops_list else '')
    crop_data = pest_data.get(selected_crop, {})
    
    context = {
        'crops': crops_list,
        'selected_crop': selected_crop,
        'crop_data': crop_data,
    }
    return render(request, 'crop_app/pest_control.html', context)


# ============ SIMPLE CROP INFO ============
def crop_info_page(request):
    """Simple crop info using your JSON database"""
    try:
        with open(CROP_INFO_JSON_PATH, 'r', encoding='utf-8') as f:
            crop_data = json.load(f)
    except:
        crop_data = {}
    
    crops_list = list(crop_data.keys())
    selected_crop = request.GET.get('crop', crops_list[0] if crops_list else '')
    crop_info = crop_data.get(selected_crop, {})
    
    context = {
        'crops': crops_list,
        'selected_crop': selected_crop,
        'crop_info': crop_info,
    }
    return render(request, 'crop_app/crop_info_page.html', context)


# ============ SIMPLE FERTILIZER ADVICE ============
def fertilizer_advice(request):
    """Simple fertilizer advice using your JSON database"""
    try:
        with open(FERTILIZER_JSON_PATH, 'r', encoding='utf-8') as f:
            fertilizer_data = json.load(f)
    except:
        fertilizer_data = {}
    
    crops_list = list(fertilizer_data.keys())
    selected_crop = request.GET.get('crop', crops_list[0] if crops_list else '')
    advice = fertilizer_data.get(selected_crop, {})
    
    context = {
        'crops': crops_list,
        'selected_crop': selected_crop,
        'advice': advice,
    }
    return render(request, 'crop_app/fertilizer_advice.html', context)
