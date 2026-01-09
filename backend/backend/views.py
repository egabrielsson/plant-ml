import json
import os
import random
import string
import base64
import uuid
import cv2
import numpy as np
import requests
from pathlib import Path

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .utils.gcs import upload_to_gcs, file_exists_in_gcs, upload_training_image_to_gcs
from .models import User, Prediction, CareInstructions


# ML Service URL - all ML data access goes through this
ML_SERVICE_URL = os.environ.get('ML_SERVICE_URL', 'http://ml-service:9000')


def health_check(request):
    """Simple health check endpoint"""
    return JsonResponse({
        "status": "ok",
        "message": "Backend is running!",
        "service": "Django Backend"
    })


def public_stats_view(request):
    """Public stats endpoint - returns best model accuracy for landing page.
    Fetches data from ML service API instead of direct DB access."""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)
    
    try:
        response = requests.get(f'{ML_SERVICE_URL}/stats', timeout=10)
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            # Fallback defaults on ML service error
            return JsonResponse({
                "accuracy": 82.5,
                "f1_score": 80.0,
                "species_count": 1081
            }, status=200)
    except requests.exceptions.RequestException:
        # Return reasonable defaults on connection error
        return JsonResponse({
            "accuracy": 82.5,
            "f1_score": 80.0,
            "species_count": 1081
        }, status=200)


def generate_user_id():
    """Generate a random 16-character alphanumeric string"""
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(16))


# Hardcoded admin user ID (16 chars). Only this user is treated as admin.
ADMIN_USER_ID = "ADMINUSERID12345"


@csrf_exempt
def register_view(request):
    """Create a new user with a generated 16-digit ID"""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = generate_user_id()
    
    # Ensure uniqueness
    while User.objects.filter(user_id=user_id).exists():
        user_id = generate_user_id()

    user = User.objects.create(
        user_id=user_id,
        is_admin=(user_id == ADMIN_USER_ID)
    )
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
        # Enforce hardcoded admin flag on every login
        if user_id == ADMIN_USER_ID and not user.is_admin:
            user.is_admin = True
            user.save(update_fields=["is_admin"])
        if user_id != ADMIN_USER_ID and user.is_admin:
            user.is_admin = False
            user.save(update_fields=["is_admin"])
        return JsonResponse({"user_id": user.user_id, "is_admin": user.is_admin}, status=200)
    except User.DoesNotExist:
        # Auto-provision the hardcoded admin if it doesn't exist yet
        if user_id == ADMIN_USER_ID:
            user = User.objects.create(user_id=user_id, is_admin=True)
            return JsonResponse({"user_id": user.user_id, "is_admin": True}, status=200)
        return JsonResponse({"error": "User not found"}, status=404)

@csrf_exempt
def me_view(request):
    """Get current user info based on userId query param"""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)
    
    try:
        user_id = request.GET.get('userId', '').strip()
        
        if not user_id or len(user_id) != 16:
            return JsonResponse({"error": "Invalid userId"}, status=400)
        
        try:
            user = User.objects.get(user_id=user_id)
            # Always enforce hardcoded admin status based on ADMIN_USER_ID
            is_admin = (user_id == ADMIN_USER_ID)
            return JsonResponse({
                "user_id": user.user_id,
                "is_admin": is_admin
            }, status=200)
        except User.DoesNotExist:
            return JsonResponse({"error": "User not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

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

def decode_base64_image(data_url):
    """Decode base64 image data URL to OpenCV image."""
    if "," in data_url:
        data_url = data_url.split(",")[1]
    img_bytes = base64.b64decode(data_url)
    img_array = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(img_array, cv2.IMREAD_COLOR)


def process_image_quality(img):
    """
    Check image quality: resolution (min 224x224), blur (Laplacian < 50), brightness (40-220).
    Returns (issues_list, is_acceptable).
    """
    issues = []
    
    h, w = img.shape[:2]
    if h < 224 or w < 224:
        issues.append("low_resolution")
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    if laplacian_var < 50:
        issues.append("too_blurry")
    
    brightness = np.mean(gray)
    if brightness < 40:
        issues.append("too_dark")
    elif brightness > 220:
        issues.append("too_bright")
    
    is_acceptable = len(issues) == 0
    return issues, is_acceptable

@csrf_exempt
def predict_plant(request):
    """Proxy request to ML service for plant prediction with image quality processing and database storage."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)
    
    try:
        user_id = None
        if 'userId' in request.POST:
            user_id = request.POST.get('userId', '').strip()
        else:
            try:
                data = json.loads(request.body) if hasattr(request, 'body') and request.body else {}
                user_id = data.get('userId', '').strip()
            except (json.JSONDecodeError, AttributeError):
                pass
        
        if not user_id:
            return JsonResponse({'error': 'userId is required'}, status=400)
        
        if len(user_id) != 16:
            return JsonResponse({'error': 'Invalid userId format'}, status=400)
        
        # Validate user exists
        try:
            user = User.objects.get(user_id=user_id)
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
        
        if 'file' not in request.FILES:
            return JsonResponse({'error': 'No file provided'}, status=400)
        
        uploaded_file = request.FILES['file']
        
        # Read file content and convert to OpenCV image for quality processing
        file_content = uploaded_file.read()
        img_array = np.frombuffer(file_content, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        
        if img is None:
            return JsonResponse({'error': 'Could not decode image'}, status=400)
        
        # Process image quality using the same logic as process_image route
        issues, is_acceptable = process_image_quality(img)
        
        # Note: We don't block on poor quality - just warn the user in the response
        # The quality warnings will be included in the response for the frontend to display
        
        # Reset file pointer for forwarding to ML service
        uploaded_file.seek(0)
        
        # Forward the file to ML service
        files = {'file': (uploaded_file.name, uploaded_file.read(), uploaded_file.content_type)}
        
        # Longer timeout for CPU-based Ollama inference (can take 30-60s)
        response = requests.post(f'{ML_SERVICE_URL}/predict', files=files, timeout=300)
        
        if response.status_code == 200:
            result = response.json()
            predictions = result.get('predictions', [])
            
            # Generate a single prediction_id for all predictions in this group
            prediction_id = uuid.uuid4()
            
            # Store the predictions
            for pred in predictions:
                Prediction.objects.create(
                    prediction_id=prediction_id,
                    user=user,
                    rank=pred.get('rank'),
                    species_id=str(pred.get('species_id', '')),
                    species_name=pred.get('species_name', ''),
                    confidence=pred.get('confidence', 0.0)
                )
            
            # Store care instructions if present
            care_instructions = result.get('care_instructions')
            if care_instructions:
                # Extract common name from care instructions
                common_name = None
                for line in care_instructions.split('\n'):
                    if line.lower().startswith('common name:'):
                        common_name = line.split(':', 1)[1].strip()
                        break
                
                CareInstructions.objects.create(
                    prediction_id=prediction_id,
                    care_instructions=care_instructions,
                    common_name=common_name
                )
            
            # Optionally include quality information in the response
            if issues:
                result['quality_warnings'] = issues
            return JsonResponse(result, status=200)
        else:
            return JsonResponse({
                'error': f'ML service error: {response.text}'
            }, status=response.status_code)
    
    except requests.exceptions.RequestException as e:
        return JsonResponse({'error': f'Failed to connect to ML service: {str(e)}'}, status=500)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def get_my_predictions(request):
    """Retrieve all predictions for a user, grouped by prediction_id."""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)
    
    try:
        user_id = request.GET.get('userId', '').strip()
        
        if not user_id:
            return JsonResponse({'error': 'userId is required'}, status=400)
        
        if len(user_id) != 16:
            return JsonResponse({'error': 'Invalid userId format'}, status=400)
        
        # Validate user exists
        try:
            user = User.objects.get(user_id=user_id)
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
        
        # Get all predictions
        predictions = Prediction.objects.filter(user=user).order_by('-created_at', 'rank')
        
        # Get all care instructions for this user's predictions
        prediction_ids = predictions.values_list('prediction_id', flat=True).distinct()
        care_instructions_map = {
            str(ci.prediction_id): ci.care_instructions 
            for ci in CareInstructions.objects.filter(prediction_id__in=prediction_ids)
        }
        
        # Group predictions
        grouped_predictions = {}
        for pred in predictions:
            pred_id = str(pred.prediction_id)
            if pred_id not in grouped_predictions:
                grouped_predictions[pred_id] = {
                    'prediction_id': pred_id,
                    'created_at': pred.created_at.isoformat(),
                    'predictions': [],
                    'care_instructions': care_instructions_map.get(pred_id)
                }
            
            grouped_predictions[pred_id]['predictions'].append({
                'rank': pred.rank,
                'species_id': pred.species_id,
                'species_name': pred.species_name,
                'confidence': pred.confidence
            })
        
        result = list(grouped_predictions.values())
        result.sort(key=lambda x: x['created_at'], reverse=True)
        
        return JsonResponse({'predictions': result}, status=200)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def admin_models_view(request):
    """Fetch all model versions from ML service API."""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    # Admin gate
    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.get(f'{ML_SERVICE_URL}/models', timeout=30)
        if response.status_code == 200:
            return JsonResponse(response.json(), safe=False, status=200)
        else:
            return JsonResponse({"error": f"ML service error: {response.text}"}, status=response.status_code)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to fetch models: {str(e)}"}, status=500)


@csrf_exempt
def activate_model_view(request):
    """Activate a specific model version via ML service API."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        data = json.loads(request.body)
        version_id = data.get("version_id", "").strip()
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not version_id:
        return JsonResponse({"error": "version_id required"}, status=400)

    try:
        # Call ML service to activate the model (it handles DB update + model reload)
        response = requests.post(
            f'{ML_SERVICE_URL}/models/activate',
            json={"version_id": version_id},
            timeout=60
        )
        
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            error_detail = response.json().get('detail', response.text)
            return JsonResponse({"error": error_detail}, status=response.status_code)
            
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to activate model: {str(e)}"}, status=500)


@csrf_exempt
def evaluate_model_view(request, version_id):
    """Trigger evaluation for a specific model version via ML service API."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.post(
            f'{ML_SERVICE_URL}/models/{version_id}/evaluate',
            timeout=10  # Short timeout - evaluation runs in background
        )
        
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            error_detail = response.json().get('detail', response.text)
            return JsonResponse({"error": error_detail}, status=response.status_code)
            
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to start evaluation: {str(e)}"}, status=500)


@csrf_exempt
def evaluate_all_models_view(request):
    """Trigger evaluation for all models without scores via ML service API."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.post(
            f'{ML_SERVICE_URL}/models/evaluate-all',
            timeout=10  # Short timeout - evaluation runs in background
        )
        
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            error_detail = response.json().get('detail', response.text)
            return JsonResponse({"error": error_detail}, status=response.status_code)
            
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to start evaluation: {str(e)}"}, status=500)


@csrf_exempt
def rollback_model_view(request):
    """Rollback to the previous active model version via ML service API."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        # Call ML service to rollback (it handles DB update + model reload)
        response = requests.post(f'{ML_SERVICE_URL}/models/rollback', timeout=60)
        
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            error_detail = response.json().get('detail', response.text)
            return JsonResponse({"error": error_detail}, status=response.status_code)
            
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to rollback: {str(e)}"}, status=500)


@csrf_exempt
def model_performance_view(request):
    """Fetch model performance metrics from ML service API."""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.get(f'{ML_SERVICE_URL}/models/performance', timeout=30)
        if response.status_code == 200:
            return JsonResponse(response.json(), safe=False, status=200)
        else:
            return JsonResponse({"error": f"ML service error: {response.text}"}, status=response.status_code)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to fetch performance metrics: {str(e)}"}, status=500)


@csrf_exempt
def upload_training_images_view(request):
    """Upload training images for a new species to GCS and register with ML service."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.POST.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    species_name = request.POST.get('speciesName', '').strip()
    if not species_name:
        return JsonResponse({"error": "speciesName is required"}, status=400)

    files = request.FILES.getlist('files')
    if not files:
        return JsonResponse({"error": "No files provided"}, status=400)

    try:
        uploaded = []
        species_id = None
        
        for file in files:
            if not file.content_type.startswith('image/'):
                continue

            # Upload to GCS
            gcs_path = upload_training_image_to_gcs(file, species_name)
            
            # Register with ML service
            response = requests.post(
                f'{ML_SERVICE_URL}/training/upload',
                data={
                    'species_name': species_name,
                    'gcs_path': gcs_path,
                    'filename': file.name,
                    'uploaded_by': user_id
                },
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                species_id = result.get('species_id', species_id)
                uploaded.append({"filename": file.name, "gcs_path": gcs_path})
            else:
                print(f"Warning: Failed to register image {file.name} with ML service: {response.text}")

        if not uploaded:
            return JsonResponse({"error": "No valid images were uploaded"}, status=400)

        return JsonResponse({
            "message": f"Uploaded {len(uploaded)} images for {species_name}",
            "species_id": species_id,
            "species_name": species_name,
            "uploaded_count": len(uploaded),
            "files": uploaded
        }, status=201)

    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Upload failed: {str(e)}"}, status=500)


@csrf_exempt
def get_training_status_view(request):
    """Get pending training images and species ready for retraining from ML service."""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.get(f'{ML_SERVICE_URL}/training/status/detailed', timeout=30)
        if response.status_code == 200:
            return JsonResponse(response.json(), status=200)
        else:
            return JsonResponse({"error": f"ML service error: {response.text}"}, status=response.status_code)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Failed to get status: {str(e)}"}, status=500)


@csrf_exempt
def trigger_retrain_view(request):
    """Trigger model retraining for pending species."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.post(f'{ML_SERVICE_URL}/retrain', timeout=600)
        
        if response.status_code == 200:
            result = response.json()
            
            # Reload the model so predictions use the new checkpoint
            try:
                reload_response = requests.post(f'{ML_SERVICE_URL}/reload', timeout=30)
                reload_response.raise_for_status()
                print(f"ML service reloaded after training: {reload_response.json()}")
            except requests.exceptions.RequestException as e:
                print(f"Warning: Failed to reload ML service after training: {e}")
            
            return JsonResponse({
                "message": "Retraining completed successfully",
                "result": result
            }, status=200)
        else:
            return JsonResponse({
                "error": f"ML service returned error: {response.text}"
            }, status=response.status_code)

    except requests.exceptions.Timeout:
        return JsonResponse({"error": "Retraining timed out (>10 minutes)"}, status=504)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Retraining failed: {str(e)}"}, status=500)


@csrf_exempt
def accept_model_view(request):
    """Accept (promote) experimental model to production."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.post(f'{ML_SERVICE_URL}/accept', timeout=120)
        
        if response.status_code == 200:
            result = response.json()
            
            # Reload the model so predictions use the accepted checkpoint
            try:
                reload_response = requests.post(f'{ML_SERVICE_URL}/reload', timeout=30)
                reload_response.raise_for_status()
                print(f"ML service reloaded after accept: {reload_response.json()}")
            except requests.exceptions.RequestException as e:
                print(f"Warning: Failed to reload ML service after accept: {e}")
            
            return JsonResponse({
                "message": "Model accepted successfully",
                "result": result
            }, status=200)
        else:
            return JsonResponse({
                "error": f"ML service returned error: {response.text}"
            }, status=response.status_code)

    except requests.exceptions.Timeout:
        return JsonResponse({"error": "Accept timed out"}, status=504)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Accept failed: {str(e)}"}, status=500)


@csrf_exempt
def reload_model_view(request):
    """Manually reload the ML model."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        response = requests.post(f'{ML_SERVICE_URL}/reload', timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return JsonResponse(result, status=200)
        else:
            return JsonResponse({
                "error": f"ML service returned error: {response.text}"
            }, status=response.status_code)

    except requests.exceptions.Timeout:
        return JsonResponse({"error": "Reload timed out"}, status=504)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Failed to connect to ML service: {str(e)}"}, status=503)
    except Exception as e:
        return JsonResponse({"error": f"Reload failed: {str(e)}"}, status=500)