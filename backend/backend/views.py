import json
import os
import random
import string
import base64
import uuid
import cv2
import numpy as np
import requests
import sqlite3
import os
from pathlib import Path

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .utils.gcs import upload_to_gcs, file_exists_in_gcs
from .models import User, Prediction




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


# Hardcoded admin user ID (16 chars). Only this user is treated as admin.
ADMIN_USER_ID = "ADMINUSERID12345"


def get_ml_db_path():
    """Get the path to ml_data.db relative to project root"""
    # In Docker, backend is at /app/backend, so /app/ml/ml_data.db is the mounted path
    db_path = Path("/app/ml/ml_data.db")
    if db_path.exists():
        return db_path
    
    # Fallback: try resolving from current file location (for local dev)
    base_dir = Path(__file__).resolve().parent.parent.parent
    fallback_path = base_dir / "ml" / "ml_data.db"
    if fallback_path.exists():
        return fallback_path
    
    # Return the Docker path as default
    return db_path


def query_model_versions():
    """Query model_versions table from ml_data.db"""
    try:
        db_path = get_ml_db_path()
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, version_type, training_accuracy, validation_accuracy, 
                   test_accuracy, is_active, created_at
            FROM model_versions
            ORDER BY created_at DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    except Exception as e:
        raise Exception(f"Failed to query model versions: {str(e)}")


def update_model_active_status(model_id, is_active):
    """Update the is_active status of a model version"""
    try:
        db_path = get_ml_db_path()
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        if is_active:
            # Deactivate all other models
            cursor.execute("UPDATE model_versions SET is_active = 0")
            # Activate this one
            cursor.execute("UPDATE model_versions SET is_active = 1 WHERE id = ?", (model_id,))
        else:
            cursor.execute("UPDATE model_versions SET is_active = 0 WHERE id = ?", (model_id,))
        
        conn.commit()
        conn.close()
    except Exception as e:
        raise Exception(f"Failed to update model status: {str(e)}")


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
        
        # Return if image quality is not acceptable
        if not is_acceptable:
            return JsonResponse({
                'error': 'Image quality is too low for accurate prediction',
                'quality_warnings': issues
            }, status=400)
        
        # Reset file pointer for forwarding to ML service
        uploaded_file.seek(0)
        
        # Forward the file to ML service
        files = {'file': (uploaded_file.name, uploaded_file.read(), uploaded_file.content_type)}
        ml_service_url = os.environ.get('ML_SERVICE_URL', 'http://ml-service:9000') + '/predict'
        
        # Longer timeout for CPU-based Ollama inference (can take 30-60s)
        response = requests.post(ml_service_url, files=files, timeout=300)
        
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
    """Fetch all model versions from ml_data.db."""
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    # Admin gate
    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        db_path = get_ml_db_path()
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            """
            SELECT id, version_type, training_accuracy, validation_accuracy,
                   test_accuracy, is_active, created_at, checkpoint_path
            FROM model_versions
            ORDER BY created_at DESC
            """
        )
        all_rows = cursor.fetchall()
        conn.close()

        # Only include rows that have a checkpoint blob present in GCS
        visible_rows = [
            row for row in all_rows
            if row['checkpoint_path'] and file_exists_in_gcs(row['checkpoint_path'])
        ]

        data = [
            {
                "versionId": f"v{row['version_type']}",
                "timestamp": row['created_at'],
                "accuracy": row['test_accuracy'] if row['test_accuracy'] is not None else row['validation_accuracy'],
                "status": "ACTIVE" if row['is_active'] else "INACTIVE",
            }
            for row in visible_rows
        ]
        return JsonResponse(data, safe=False, status=200)
    except Exception as e:
        return JsonResponse({"error": f"Failed to fetch models: {str(e)}"}, status=500)


@csrf_exempt
def activate_model_view(request):
    """Activate a specific model version and deactivate others."""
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
        db_path = get_ml_db_path()
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, checkpoint_path FROM model_versions WHERE version_type = ?", 
            (version_id.replace('v', ''),)
        )
        model = cursor.fetchone()
        
        if not model:
            conn.close()
            return JsonResponse({"error": f"Model version {version_id} not found"}, status=404)
        
        if not model['checkpoint_path']:
            conn.close()
            return JsonResponse(
                {"error": f"Model version {version_id} has no checkpoint configured"}, 
                status=400
            )
        
        model_id = model['id']
        version_type = version_id.replace('v', '')
        
        try:
            cursor.execute("ALTER TABLE model_versions ADD COLUMN last_activated_at TIMESTAMP")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        cursor.execute("UPDATE model_versions SET is_active = 0")
        cursor.execute(
            "UPDATE model_versions SET is_active = 1, last_activated_at = CURRENT_TIMESTAMP WHERE id = ?", 
            (model_id,)
        )
        conn.commit()
        
        # Notify ML service to reload the model
        try:
            response = requests.post('http://ml:9000/reload', json={"version_type": version_type}, timeout=15)
            response.raise_for_status()
            print(f"ML service reloaded successfully: {response.json()}")
        except requests.exceptions.RequestException as e:
            print(f"Error: ML service reload failed: {e}")
            cursor.execute("UPDATE model_versions SET is_active = 0 WHERE id = ?", (model_id,))
            cursor.execute("""
                UPDATE model_versions SET is_active = 1 
                WHERE id = (
                    SELECT id FROM model_versions 
                    WHERE is_active = 0 AND last_activated_at IS NOT NULL
                    ORDER BY last_activated_at DESC LIMIT 1
                )
            """)
            conn.commit()
            conn.close()
            return JsonResponse(
                {"error": f"Failed to reload ML service: {str(e)}"}, 
                status=500
            )
        
        conn.close()
        
        return JsonResponse({
            "message": f"Model {version_id} activated",
            "versionId": version_id,
            "status": "ACTIVE"
        }, status=200)
    except Exception as e:
        return JsonResponse({"error": f"Failed to activate model: {str(e)}"}, status=500)



@csrf_exempt
def rollback_model_view(request):
    """Rollback to the previous active model version."""
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        db_path = get_ml_db_path()
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute("ALTER TABLE model_versions ADD COLUMN last_activated_at TIMESTAMP")
            conn.commit()
        except sqlite3.OperationalError:
            pass
        
        # Get the currently active model
        cursor.execute("SELECT id, version_type, checkpoint_path FROM model_versions WHERE is_active = 1 LIMIT 1")
        current_active = cursor.fetchone()
        
        if not current_active:
            conn.close()
            return JsonResponse({"error": "No active model found"}, status=400)
        
        cursor.execute("""
            SELECT id, version_type, checkpoint_path, last_activated_at 
            FROM model_versions 
            WHERE is_active = 0 AND last_activated_at IS NOT NULL
            ORDER BY last_activated_at DESC 
            LIMIT 1
        """)
        previous = cursor.fetchone()
        
        if not previous:
            conn.close()
            return JsonResponse(
                {"error": "No previous model version available for rollback. At least one model must remain active."}, 
                status=400
            )
        
        # Validate that the previous model has a checkpoint
        if not previous['checkpoint_path']:
            conn.close()
            return JsonResponse(
                {"error": f"Previous model v{previous['version_type']} has no checkpoint configured"}, 
                status=400
            )
        
        # Deactivate current, activate previous
        cursor.execute("UPDATE model_versions SET is_active = 0 WHERE id = ?", (current_active['id'],))
        cursor.execute(
            "UPDATE model_versions SET is_active = 1, last_activated_at = CURRENT_TIMESTAMP WHERE id = ?", 
            (previous['id'],)
        )
        conn.commit()
        
        # Notify ML service to reload the model
        try:
            response = requests.post(
                'http://ml:9000/reload', 
                json={"version_type": previous['version_type']}, 
                timeout=15
            )
            response.raise_for_status()
            print(f"ML service reloaded successfully: {response.json()}")
        except requests.exceptions.RequestException as e:
            # Rollback database changes if ML service fails
            print(f"Error: ML service reload failed: {e}")
            cursor.execute("UPDATE model_versions SET is_active = 0 WHERE id = ?", (previous['id'],))
            cursor.execute("UPDATE model_versions SET is_active = 1 WHERE id = ?", (current_active['id'],))
            conn.commit()
            conn.close()
            return JsonResponse(
                {"error": f"Failed to reload ML service: {str(e)}"}, 
                status=500
            )
        
        conn.close()
        
        return JsonResponse({
            "message": f"Rolled back from v{current_active['version_type']} to v{previous['version_type']}",
            "previousVersionId": f"v{previous['version_type']}",
            "previousStatus": "ACTIVE"
        }, status=200)
    except Exception as e:
        return JsonResponse({"error": f"Failed to rollback: {str(e)}"}, status=500)

@csrf_exempt
def model_performance_view(request):
    if request.method != "GET":
        return JsonResponse({"error": "GET request required"}, status=405)

    user_id = request.GET.get('userId', '').strip()
    if not user_id or len(user_id) != 16:
        return JsonResponse({"error": "Invalid userId"}, status=400)

    if user_id != ADMIN_USER_ID:
        return JsonResponse({"error": "Forbidden"}, status=403)

    try:
        db_path = get_ml_db_path()
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT mp.version_type, mp.accuracy, mp.precision, mp.recall, 
                   mp.f1_score, mp.test_size, mp.evaluated_at,
                   mv.is_active
            FROM model_performance mp
            JOIN model_versions mv ON mp.version_type = mv.version_type
            ORDER BY mv.created_at DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()

        data = [
            {
                "versionId": f"v{row['version_type']}",
                "accuracy": round(row['accuracy'], 4) if row['accuracy'] else None,
                "precision": round(row['precision'], 4) if row['precision'] else None,
                "recall": round(row['recall'], 4) if row['recall'] else None,
                "f1Score": round(row['f1_score'], 4) if row['f1_score'] else None,
                "testSize": row['test_size'],
                "evaluatedAt": row['evaluated_at'],
                "isActive": bool(row['is_active'])
            }
            for row in rows
        ]
        
        return JsonResponse(data, safe=False, status=200)
    except Exception as e:
        return JsonResponse({"error": f"Failed to fetch performance metrics: {str(e)}"}, status=500)