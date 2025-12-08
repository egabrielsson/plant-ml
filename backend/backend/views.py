from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .utils.gcs import upload_to_gcs
import json

def health_check(request):
    """Simple health check endpoint"""
    return JsonResponse({
        "status": "ok",
        "message": "Backend is running!",
        "service": "Django Backend"
    })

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

        print(f"Received image: {image_data[:50]}...")
        
        return JsonResponse({"status": "success", "message": "Image processed successfully"}, status=200)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
