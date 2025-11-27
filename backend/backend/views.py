from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .utils.gcs import upload_to_gcs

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