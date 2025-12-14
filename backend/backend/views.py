import json
import random
import string
import base64
import cv2
import numpy as np
import requests

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .utils.gcs import upload_to_gcs
from .models import User

def health_check(request):
    """Simple health check endpoint"""
    return JsonResponse({
        "status": "ok",
        "message": "Backend is running!",
        "service": "Django Backend"
    })


def generate_user_id():
    """Generate a random 16-character alphanumeric string"""
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(16))


@csrf_exempt
def register_view(request):
    """Create a new user with a generated 16-digit ID"""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = generate_user_id()
    
    # Ensure uniqueness
    while User.objects.filter(user_id=user_id).exists():
        user_id = generate_user_id()

    user = User.objects.create(user_id=user_id)
    return JsonResponse({"user_id": user_id, "is_admin": user.is_admin}, status=201)


@csrf_exempt
def login_view(request):
    """Validate that a user ID exists"""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    try:
        data = json.loads(request.body)
        user_id = data.get("user_id", "").strip()
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid user ID"}, status=400)

    try:
        user = User.objects.get(user_id=user_id)
        return JsonResponse({"user_id": user.user_id, "is_admin": user.is_admin}, status=200)
    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)

@csrf_exempt
def upload_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    if "image" not in request.FILES:
        return JsonResponse({"error": "No image provided"}, status=400)

    img = request.FILES["image"]

    try:
        url = upload_to_gcs(img)
        return JsonResponse({"url": url}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def process_image(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    try:
        data = json.loads(request.body)
        image_data = data.get("image")
        
        if not image_data:
            return JsonResponse({"error": "No image data provided"}, status=400)

        # Decode and check image quality first
        img = decode_base64_image(image_data)
        if img is None:
            return JsonResponse({"error": "Could not decode image"}, status=400)

        issues = []
        
        # Resolution check (min 224x224 for ML models)
        h, w = img.shape[:2]
        if h < 224 or w < 224:
            issues.append("low_resolution")
        
        # Convert to grayscale for analysis
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Blur detection (Laplacian variance)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        if laplacian_var < 100:
            issues.append("too_blurry")
        
        # Brightness check (mean intensity)
        brightness = np.mean(gray)
        if brightness < 40:
            issues.append("too_dark")
        elif brightness > 220:
            issues.append("too_bright")

        # If quality issues, return early with warning (not blocking)
        if issues:
            return JsonResponse({
                "status": "quality_warning",
                "is_acceptable": False,
                "issues": issues,
                "message": "Image quality issues detected"
            }, status=200)

        # Quality OK - proceed with ML model processing
        print(f"Received image: {image_data[:50]}...")
        
        return JsonResponse({
            "status": "success",
            "is_acceptable": True,
            "issues": [],
            "message": "Image processed successfully"
        }, status=200)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


def decode_base64_image(data_url):
    """Decode base64 image data URL to OpenCV image."""
    if "," in data_url:
        data_url = data_url.split(",")[1]
    img_bytes = base64.b64decode(data_url)
    img_array = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(img_array, cv2.IMREAD_COLOR)

@csrf_exempt
def predict_plant(request):
    """Proxy request to ML service for plant prediction."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)
    
    try:
        if 'file' not in request.FILES:
            return JsonResponse({'error': 'No file provided'}, status=400)
        
        uploaded_file = request.FILES['file']
        
        # Forward the file to ML service
        files = {'file': (uploaded_file.name, uploaded_file.read(), uploaded_file.content_type)}
        ml_service_url = "http://ml:9000/predict"
        
        response = requests.post(ml_service_url, files=files, timeout=30)
        
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            return JsonResponse({
                'error': f'ML service error: {response.text}'
            }, status=response.status_code)
    
    except requests.exceptions.RequestException as e:
        return JsonResponse({'error': f'Failed to connect to ML service: {str(e)}'}, status=500)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
